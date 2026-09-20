# ⛏ Mc-Tracker

[![Release](https://img.shields.io/badge/download-latest-blue?style=flat-square)](https://github.com/C4miloN/Mc-Traker/releases)

Desktop app that automatically detects when you open and close **Minecraft Java Edition** and tracks your play time.

## Features

- **Auto-detection** — detects when Minecraft (`javaw.exe`) starts and stops every 60 seconds
- **JSON logging** — saves all session data to `sessions.json` (date, start, end, duration)
- **Total play time** — automatically accumulated across all sessions
- **Dark UI** — built with tkinter, dark theme
- **System tray** — minimizes to the system tray
- **Start with Windows** — option to launch automatically on boot
- **Portable .exe** — can be compiled into a single executable

## Downloads

Pre-built executables are available on the [Releases page](https://github.com/C4miloN/Mc-Traker/releases).

## Requirements (for running from source)

- Python 3.8+
- Dependencies: `pip install -r requirements.txt`

## Usage

```bash
python main.py
```

### Build to .exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "Mc-Tracker" main.py
```

The `.exe` will be in the `dist/` folder.

## JSON structure

```json
{
  "sesiones": [
    {
      "fecha": "2026-06-24",
      "inicio": "14:30:00",
      "fin": "16:45:00",
      "duracion_minutos": 135
    }
  ],
  "total_minutos": 135
}
```

## Controls

| Button | Action |
|--------|--------|
| 🔄 Refresh | Reload session data from JSON |
| 📋 Log | Open `sessions.json` file |
| 📊 Excel | Export `sessions.json` to an Excel report (`Sesiones` table, `Calculos`, `Dashboard` with charts) |
| ☐ Start with Windows | Add/remove auto-start registry entry |
| ☐ Start minimized to tray | Launch directly to system tray |
| Minimize (—) | Hide window to system tray |
| Close (X) | Exit the application completely |
