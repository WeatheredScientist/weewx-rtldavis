"""Nothing weewx_monitor.py emits may carry an internal ID.

Email subjects and bodies and log lines are read by people who run this monitor on
their own station: a decision, errata, issue or session number means nothing to
them. Comments and docstrings keep the IDs, so the check reads the AST: every
string constant (f-string parts included) that is not a docstring.
"""
import ast
import pathlib
import re

MONITOR = pathlib.Path(__file__).resolve().parents[1] / "weewx_monitor.py"

INTERNAL_ID = re.compile(
    r"\b(?:DEC|ERR|DISC|ADR)-\d"       # decision, errata and discovery rows
    r"|\b(?:ops|weewx|dash)#\d"        # cross-repo issues
    r"|(?<![\w&/])#\d{2,}"             # this repo's issues and PRs
    r"|\bS\d{2,}\b")                   # session numbers

DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def internal_ids(source):
    """(line, string) for every non-docstring string that carries an internal ID."""
    tree = ast.parse(source)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, DOCUMENTED) and ast.get_docstring(node, clean=False) is not None:
            docstrings.add(id(node.body[0].value))
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docstrings and INTERNAL_ID.search(node.value)]


def test_the_check_finds_what_it_is_for():
    planted = (
        '"""Module, DEC-0001."""\n'
        'def f(n):\n'
        '    """Docstring, ops#233."""\n'
        '    # comment, ERR-0005\n'
        '    log("plain (DEC-0021)")\n'
        '    log(f"{n} set aside, #394")\n'
        '    log("seen at " "S107")\n'
        '    log(f"reset #{n}: 100% of 915 MHz, ISS #1")\n'
        '    log("ERR-0005 and ops#233")\n')
    assert sorted(line for line, _ in internal_ids(planted)) == [5, 6, 7, 9]


def test_the_monitor_emits_no_internal_id():
    assert internal_ids(MONITOR.read_text()) == []
