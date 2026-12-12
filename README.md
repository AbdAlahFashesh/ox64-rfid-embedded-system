# Ox64 RFID Embedded System

Embedded Systems course project at SRH University Leipzig. It runs on a Pine64 **Ox64** (BL808, RISC-V, Linux) with an **RC522 RFID reader**, an LED and a push button.

## Features
- **Low-level driver** (`mfrc522.py`): GPIO through the Linux `gpiochip` ioctl interface and a bit-banged SPI driver for the RC522, using only the standard library
- **REST web server** (`app.py`): `GET /api/status`, `GET/POST /api/led`, `GET /api/button` and `GET /api/rfid` on port 8080, with a live control panel in `web/`
- **Event logging** (`db.py`): every button press, card scan and LED change is stored in SQLite; `view.py` prints the latest events
- **Reaction-time game** (`game.py`): players identify themselves with an RFID card and react to the LED; scores are saved per card
- **Telegram alerts** (`notify.py`): sends a message when a reaction time beats a threshold

## Run
```bash
cp config.example.ini config.ini   # add your Telegram bot token and chat id
python3 app.py                     # web panel on http://<board-ip>:8080
python3 game.py                    # reaction game
python3 view.py 20                 # last 20 events
```
On the board, the server is started at boot by an init script (`/etc/init.d/S50webserver`).

## Hardware
| Part | Ox64 GPIO |
|---|---|
| LED | 24 |
| Button (pull-up) | 28 |
| RC522 CS / SCK / MOSI / MISO | 20 / 21 / 32 / 33 |

Author: Abd Alah Fashesh
