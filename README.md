# PyCalc — Android Calculator in Pure Python

A modern, Material-inspired Android scientific calculator built **100% in Python** using [Kivy](https://kivy.org/) (zero `.kv` layout files, zero Java/Kotlin source code).

## Features

- **100% Pure Python UI & Logic**: Custom tactile rounded-pill buttons, vector-drawn backspace icon, and Material dark/light themes built directly with Python and Kivy canvas instructions.
- **Safe AST Expression Engine**: Evaluates expressions via Python's `ast` module (no `eval()`), supporting order of operations, implicit multiplication (`2(3+4)`, `2π`, `2sin(30)`), postfix percentage (`50%`, `200 × 15%`), factorial (`5!`), and auto-closed parentheses.
- **Scientific Mode (`SCI`)**: Collapsible scientific keypad with `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `log`, `ln`, `√`, `^`, `(`, `)`, `π`, `e`, `!`, and `DEG`/`RAD` angle toggle.
- **Live Preview & History (`HIST`)**: Real-time result preview as you type, error reporting (division by zero, domain errors), and persistent calculation history (`calculator_state.json`).

## Project Structure

- `main.py` — Kivy `AndroidCalculatorApp` entry point and keyboard/touch bindings
- `widgets.py` — Pure-Python custom Kivy widgets (`RoundedButton`, `BackspaceButton`, `ChipButton`, `HistoryItemCard`)
- `theme.py` — Material-inspired dark and light color palettes
- `controller.py` — Framework-independent UI state controller
- `calculator_engine.py` — Safe AST-based mathematical expression parser and formatter
- `buildozer.spec` — Android APK packaging configuration
- `tests/` — Unit tests for the engine and controller

## Run Locally

```bash
python -m venv .venv
# Activate .venv, then:
pip install -r requirements.txt
python main.py
```

## Run Unit Tests

```bash
pip install pytest
pytest -v
```

## Build Android APK via GitHub Actions

A workflow is configured in `.github/workflows/build-apk.yml` that runs `pytest` and compiles the Android debug APK using Buildozer on `ubuntu-22.04`:

```bash
git init -b main
git add .
git commit -m "Initial PyCalc Android app"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

Once pushed (or triggered manually via **Actions -> Build Android APK -> Run workflow**), download `pycalc-android-debug-apk` from the completed workflow run's **Artifacts** section.

## Build Android APK Locally (Linux / WSL2 Ubuntu)

Android APKs for Kivy apps are compiled using **Buildozer** (`python-for-android`) on Linux or WSL2 Ubuntu:

```bash
sudo apt update && sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev cmake libffi-dev libssl-dev
pip install --user buildozer cython

buildozer android debug
```

The compiled `.apk` will be written to `bin/pycalc-1.0.0-arm64-v8a_armeabi-v7a-debug.apk`.
To install directly onto a connected Android device with USB debugging enabled:

```bash
adb install -r bin/pycalc-1.0.0-arm64-v8a_armeabi-v7a-debug.apk
```
