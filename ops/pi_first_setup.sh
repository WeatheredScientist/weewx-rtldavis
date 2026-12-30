#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# First root step on the Raspberry Pi test bed (docs/PI4-TESTBED-DESIGN.md section 9, step 1).
#
#   ssh -t <pi> sudo bash pi_first_setup.sh
#
# Run once, before the timed quick start. Safe to run again. It
#   1. installs smartmontools and unattended-upgrades
#   2. allows ssh logins by key only, and never as root
#   3. turns on Debian's daily automatic security updates (no automatic reboot)
#   4. reads the boot drive's health
# and writes what it found to ~/pi-first-setup.txt, readable by the user who called sudo.
# It installs nothing the quick start installs (no Docker, no dongle rules).
set -euo pipefail

[ "$(id -u)" = 0 ] || { echo "run it with sudo" >&2; exit 1; }
user="${SUDO_USER:?run it with sudo from your own account}"
home="$(getent passwd "$user" | cut -d: -f6)"
[ -s "$home/.ssh/authorized_keys" ] || { echo "no ssh key for $user: stopping, or key-only login would lock you out" >&2; exit 1; }
report="$home/pi-first-setup.txt"

echo "1/4 installing packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q smartmontools unattended-upgrades

echo "2/4 ssh by key only"
# sshd keeps the first value it reads, so this file sorts ahead of the others.
printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' \
  > /etc/ssh/sshd_config.d/00-key-only.conf
sshd -t
systemctl reload ssh

echo "3/4 automatic security updates"
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' \
  > /etc/apt/apt.conf.d/20auto-upgrades
systemctl enable --now apt-daily.timer apt-daily-upgrade.timer

echo "4/4 drive health"
disk="/dev/$(lsblk -no PKNAME "$(findmnt -no SOURCE /)")"
{
  date
  echo "== ssh"; sshd -T | awk '/^(passwordauthentication|kbdinteractiveauthentication|permitrootlogin|pubkeyauthentication) /'
  echo "== updates"; apt-config dump | awk '/^APT::Periodic::(Update-Package-Lists|Unattended-Upgrade) /'
  systemctl is-enabled apt-daily-upgrade.timer
  echo "== drive $disk"
  # smartctl's exit code is a bit mask: old logged errors alone make it nonzero.
  rc=0; smartctl -a -d sat "$disk" || rc=$?
  echo "smartctl exit code $rc"
} > "$report"
chown "$user": "$report"; chmod 0600 "$report"
awk '/^== drive/{exit} {print}' "$report"
awk '/overall-health/' "$report"
echo "DONE. Full report: $report"
