// SPDX-License-Identifier: GPL-3.0-or-later
// Runs skynode/node/node_core.h on this computer for tests/test_skynode_*.py: one command a line in,
// one line out.
#include <iostream>
#include <sstream>
#include <string>

#include "../skynode/node/node_core.h"

using namespace skynode;

int main() {
  static State s;
  static char out[8192];
  const Settings settings{"sky1", "test", 14, 2, 2, 2, false};
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    std::string command;
    in >> command;
    unsigned long a = 0, b = 0, c = 0, d = 0, e = 0;
    if (command == "start") { in >> a; start(s, a); std::cout << s.boot; }
    else if (command == "sky") { in >> a >> b >> c; keep_sky(s, a, b, c); std::cout << s.sky.count; }
    else if (command == "strike") { in >> a >> b >> c >> d; keep_strike(s, a, b, c, d); std::cout << s.strikes.count; }
    else if (command == "due") { in >> a; std::cout << sky_due(s, a) << ' ' << send_due(s, a) << ' ' << sleep_for(s, a); }
    else if (command == "begin") { in >> a; send_started(s, a); std::cout << 1; }
    else if (command == "end") { in >> a >> b; send_ended(s, a, b); std::cout << s.next_send; }
    else if (command == "noise") { in >> a >> b; std::cout << noise_heard(s, a, b); }
    else if (command == "deafover") { in >> a; std::cout << deaf_over(s, a); }
    else if (command == "message") {
      in >> a >> b;
      const size_t n = message(s, settings, Health{3987, -61}, a, out, b ? b : sizeof out);
      std::cout << std::string(out, n);
    }
    else if (command == "taken") {
      std::string rest;
      std::getline(in >> std::ws, rest);
      const bool ok = taken(s, rest.c_str());
      std::cout << ok << ' ' << s.sky.count << ' ' << s.strikes.count;
    }
    else if (command == "word") { in >> a >> b >> c >> d >> e; std::cout << sensor_word(a, b, c, d, e); }
    else if (command == "step") {
      uint32_t hz[16];
      for (auto& h : hz) in >> h;
      const uint8_t step = best_step(hz);
      std::cout << unsigned(step) << ' ' << tuned(hz[step]);
    }
    else std::cout << "?";
    std::cout << std::endl;
  }
}
