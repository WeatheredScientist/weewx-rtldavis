# The sky and lightning node

A small battery box that reads the infrared sky temperature every minute and listens for lightning. The design, its pass marks and its
unknowns are in [`docs/SKY-NODE-DESIGN.md`](../docs/SKY-NODE-DESIGN.md) (DEC-0283). It is separate from the WeeWX driver: nothing here is in the image.

**State, 2027-01-01:** written and tested on made-up readings. It has never run on a board, because there is none yet.

| File | What it is |
|---|---|
| `node/node.ino` | the board's program: sensors, sleep, Wi-Fi |
| `node/node_core.h` | its decisions, with no hardware in them; tested on any computer |
| `node/secrets.example.h` | copy to `secrets.h` (never committed) and fill in |
| `receiver.py` | takes the readings and appends them to a file |

## Wiring

| Waveshare 13461 | Feather V2 |
|---|---|
| VCC | the sensor plug's **3.3 V** (red). Never 5 V |
| GND, SDA, SCL | the sensor plug's ground, 22, 20 |

| DFRobot SEN0290 | Feather V2 |
|---|---|
| VCC, GND | `3V`, `GND` |
| SDA, SCL | `33`, `32` |
| IRQ | `27` |

- Set both address switches on the lightning board for address 0x03.
- Take off its red light or the resistor R5. The light uses ten times what the chip does.
- If the lightning board's data line is unreliable, add a 10 kΩ resistor from `33` to `3V`.
- The node works without the lightning board: it reports `lightning_ok` 0 and looks for it again at each scheduled send.

## The receiver

It listens on **one TCP port, 8433**, for `POST /v1/node`. It checks a signature, limits the size, runs nothing it is sent and opens no connection.

```bash
python3 receiver.py --dir ~/sky-node/data --key-file ~/sky-node/key --setup ~/sky-node/setup.json
```

- The key file holds at least 32 random characters, the same as `NODE_KEY`, with permissions 600.
- The setup file says what the node cannot know: `{"part": "MLX90614ESF-BCC", "view_deg": 35, "emissivity": 1.0, "tilt_deg": 10, "spot": "bench"}`.
  `spot` is a label, never a location. Change the file and restart the receiver after every change to the box.

## The message

```json
{"v": 1, "node": "sky1", "boot": 2882400001, "t": 86400,
 "sky": [[1441, 86340, 12657, 13657]],
 "strikes": [[3, 86100, 12, 51234, 0]],
 "st": {"mv": 3987, "rssi": -61}, "cfg": {"fw": "0.1.0", "gain": 14}}
```

- `boot` is a random number chosen at each power-up. `t` is seconds since then.
- `sky`: number, `t`, sky and sensor as the chip sent them. 65535 means no answer, or a damaged one.
- `strikes`: number, `t`, the chip's distance code, its strength figure, and 1 if Wi-Fi was on.
- `st` and `cfg` are health and settings. Counts run since power-up, so a lost message loses none.
- `X-Signature` is the HMAC-SHA256 of the body, in hex.

The answer is `ok <boot> <sky> <strikes>`: the highest numbers now on disk. The node forgets only those. Anything else, or silence, and it
sends them again. Each reading is stored once, by `boot` and number, and its time is fixed when it first arrives.
The body is signed but not encrypted: anyone on the same Wi-Fi can read the sky temperature, and cannot forge it.
