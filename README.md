# Quoridor with Classical AI

Term project for **CSE472s: Artificial Intelligence**, Fall 2026, Ain Shams University, Faculty of Engineering.

Quoridor is a board game for two players. Each player tries to be the first to walk their pawn to the opposite side of the board. On each turn you either move your pawn one step or place a wall to make your opponent's way longer, but you may never close their last path.

This version is written in Python with Pygame. You can play against a friend on the same computer, or against a computer player with three levels built on classical search: a greedy player, minimax, and alpha-beta pruning with iterative deepening.

**Play on Windows without installing anything:** [Quoridor.exe on Google Drive](https://drive.google.com/drive/folders/1RN93vsFCWm4U4FeVwgc4tnqYVuyfUOY0)

**Demo video:** [video on Google Drive](https://drive.google.com/drive/folders/1RN93vsFCWm4U4FeVwgc4tnqYVuyfUOY0)

![A game against the Hard computer player](docs/screenshots/game_hard.png)

| Start screen | Placing a wall | End of a game |
|---|---|---|
| ![Start screen](docs/screenshots/menu.png) | ![Wall preview](docs/screenshots/wall_preview.png) | ![Winner message](docs/screenshots/winner.png) |

## Install and run

### Windows: the .exe

For 64-bit Windows 10 or 11. Download `Quoridor.exe` from the link above and double-click it. It takes a few seconds to open. Python is not needed.

The file is not signed, so Windows may show "Windows protected your PC". Click **More info**, then **Run anyway**.

### Any system: from the code

You need Python 3.10 or newer.

```
git clone https://github.com/Abdo20036/quoridor-ai.git
cd quoridor-ai
pip install -r requirements.txt
python main.py
```

Only Pygame is needed to play. The other packages in `requirements.txt` are for the tests and the report's charts.

## How to play

Choose the settings on the start screen and press **Start game**. Blue starts at the bottom and moves first. Orange starts at the top. The coloured edge at the top or bottom of the board marks each player's goal.

| To do this | Do this |
|---|---|
| Move your pawn | Click one of the gold squares |
| Place a wall | Point at the gap between two squares and click. The preview is green if the wall is legal and red with a white cross if it is not |
| Undo / redo | **Undo** and **Redo** buttons, or Ctrl+Z and Ctrl+Y |
| Save / load | **Save** and **Load** buttons, or Ctrl+S and Ctrl+O |
| Restart | **Reset** button, or Ctrl+N |
| Back to the start screen | **Menu** button, or Esc |

If a move is not allowed, the side panel says why. Against the computer, Undo takes back your last move and the computer's reply.

### Rules in short

- A pawn moves one square up, down, left or right, and cannot pass through walls.
- If the pawns are next to each other, you may jump straight over your opponent. If a wall or the board edge is behind them, you may move diagonally around them instead.
- A wall is two squares long. Walls cannot overlap, cross or be moved.
- A wall may never block a player's last path to their goal.

## Computer levels

| Level | How it chooses a move |
|---|---|
| Easy | Greedy: steps along its shortest path and never places a wall |
| Medium | Minimax, always 3 moves deep |
| Hard | Alpha-beta pruning with move ordering and iterative deepening, limited to 2 seconds per move |

## Extra features

- Undo and redo
- Save and load. Games are stored as small JSON files in a `saves` folder, next to the .exe or in the project folder
- Board sizes 5x5, 7x7, 9x9 and 11x11, with 0 to 20 walls for each player

## Project structure

```
main.py               starts the game
quoridor/game/        rules, path-finding, undo/redo, saved games (no Pygame, no AI)
quoridor/ai/          evaluation function, minimax, alpha-beta, the three levels
quoridor/ui/          the Pygame interface, with its pixel art and font drawn in code
experiments/          the experiments and charts in the report
experiments/results/  their saved results
tests/                automatic tests
```

## Tests

```
python -m pytest
```

## Building the .exe

```
pip install pyinstaller
pyinstaller --onefile --windowed --name Quoridor --icon docs/icon.ico --exclude-module numpy main.py
```

The result is `dist/Quoridor.exe`.

## Repeating the experiments

Run these from the project folder. The matches with the Hard level take several minutes each, because it uses its full 2 seconds per move.

```
python -m experiments.tournament medium-easy hard-easy hard-medium hard-random
python -m experiments.pruning
python -m experiments.tune_weights walls
python -m experiments.tune_weights mobility
python -m experiments.tune_weights race
python -m experiments.weight_example
python -m experiments.charts
```

## Team

| Name | Student ID | Part | Folder |
|---|---|---|---|
| Tarek Hossam eldin | 2200595 | Game rules and path-finding | `quoridor/game/` |
| Abdelrahman Ahmed Shawky | 2200585 | AI search and evaluation | `quoridor/ai/` |
| Mohamed Samy Abdelfattah Ali | 2200685 | User interface | `quoridor/ui/` |
| Ahmed Mohamed Mohyeldin | 2200955 | Experiments and report | `experiments/` |
