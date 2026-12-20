# Maze Runner

**The classic snake game, rebuilt around ever-changing mazes and fast-paced combos.**\
Three game modes, power-ups, achievements and a global leaderboard, free on macOS, Windows and Linux.

[![Release](https://img.shields.io/github/v/release/shafiullahshafin/Maze-Runner?style=flat-square&color=0969da&label=release)](https://github.com/shafiullahshafin/Maze-Runner/releases/latest)
[![Platforms](https://img.shields.io/badge/platforms-macOS%20%7C%20Windows%20%7C%20Linux-0969da?style=flat-square)](https://github.com/shafiullahshafin/Maze-Runner/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-0969da?style=flat-square)](LICENSE)

![Maze mode: the snake moves through a symmetric maze with portals, an open exit gate, a golden apple and an active x3 combo](docs/screenshots/gameplay.png)

Maze Runner takes the classic snake formula and adds structure and depth. Play an endless arena, fight your way through a new maze every level, or race a 60-second clock. There is no sign-up: enter a player name and start playing, online or offline.

## Features

- **Three modes:** Classic, Maze and Blitz, each with Easy, Medium and Hard difficulty
- **Procedural mazes** with portals and an exit gate, different on every level
- **Combos and power-ups:** chain apples for up to x5 points, and use Golden Apple, Ghost, Slow-Mo and Snip
- **Global leaderboard** for each mode and difficulty; scores made offline upload when you reconnect
- **12 achievements** and a profile with your career statistics
- **Keyboard, mouse and gamepad** support, with a resizable window and fullscreen
- **Accessibility:** four themes including Daylight and High Contrast, a Reduced Motion option and adjustable volume

## Screenshots

| Main menu | Leaderboard |
| :---: | :---: |
| ![Main menu with mode and difficulty selectors](docs/screenshots/menu.png) | ![Leaderboard with medals and the current player highlighted](docs/screenshots/leaderboard.png) |
| **Profile and achievements** | **Run summary** |
| ![Profile screen with career statistics and achievements](docs/screenshots/profile.png) | ![Game-over summary with score, personal best and run statistics](docs/screenshots/game-over.png) |

## Getting Started

Download the zip for your platform (macOS, Windows or Linux) from the [latest release](https://github.com/shafiullahshafin/Maze-Runner/releases/latest), extract it and run **Maze Runner**.

> [!NOTE]
> The macOS app is not notarised. On first launch, right-click it, choose **Open**, then confirm.

To run from source instead, you need Python 3.10 or later:

```bash
git clone https://github.com/shafiullahshafin/Maze-Runner.git
cd Maze-Runner
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## How to Play

Steer the snake to eat apples and grow. Hitting a wall or your own tail costs a life, or time in Blitz.

| Mode | Goal |
| :--- | :--- |
| **Classic** | Survive in an open arena where the edges wrap around. |
| **Maze** | Eat enough apples to open the exit, then reach it to move on to a new maze. |
| **Blitz** | Score as much as you can in 60 seconds. Apples add time; crashes cost time. |

| Pick-up | Effect |
| :--- | :--- |
| Apple | Grow by one and score points. |
| Golden Apple | Grow by three and score five times as much. |
| Ghost | Pass through walls and your tail for 6 seconds. |
| Slow-Mo | Slow down for 6 seconds. |
| Snip | Remove a third of your tail. |

Eat again within 3 seconds to build a combo of up to x5. Higher difficulties are faster and multiply your score by up to x2.

## Controls

| Action | Keyboard | Gamepad |
| :--- | :--- | :--- |
| Move / navigate | Arrow keys or `W` `A` `S` `D` | D-pad or left stick |
| Select | `Enter` or `Space` | A |
| Pause | `P` or `Esc` | Start |
| Back | `Esc` | B |
| Fullscreen | `F11` | Not mapped |

Menus also work with the mouse. Change the theme, volume and other options in **Settings**.

## License

Released under the [MIT License](LICENSE).
