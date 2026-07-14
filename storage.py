import json
import os
import sys
from datetime import datetime

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(BASE_DIR, "sessions.json")


def _default_data():
    return {"sesiones": [], "total_minutos": 0}


def load_data():
    if not os.path.exists(DATA_FILE):
        data = _default_data()
        save_data(data)
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return _default_data()


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def start_session(inicio):
    data = load_data()
    data["sesiones"].append({
        "fecha": inicio.strftime("%Y-%m-%d"),
        "inicio": inicio.strftime("%H:%M:%S"),
        "fin": None,
        "duracion_minutos": None
    })
    save_data(data)


def end_session(fin):
    data = load_data()
    for session in reversed(data["sesiones"]):
        if session["fin"] is None:
            inicio = datetime.strptime(
                f"{session['fecha']} {session['inicio']}", "%Y-%m-%d %H:%M:%S"
            )
            duracion = int((fin - inicio).total_seconds() / 60)
            session["fin"] = fin.strftime("%H:%M:%S")
            session["duracion_minutos"] = duracion
            data["total_minutos"] += duracion
            save_data(data)
            return
    save_data(data)


HEARTBEAT_FILE = os.path.join(BASE_DIR, ".heartbeat")


def has_open_session():
    data = load_data()
    return any(s["fin"] is None for s in data["sesiones"])


def write_heartbeat():
    with open(HEARTBEAT_FILE, "w") as f:
        f.write(datetime.now().isoformat())


def read_heartbeat():
    try:
        with open(HEARTBEAT_FILE, "r") as f:
            return datetime.fromisoformat(f.read().strip())
    except (FileNotFoundError, ValueError):
        return None


def get_last_completed_session():
    data = load_data()
    for session in reversed(data["sesiones"]):
        if session["fin"] is not None:
            return session
    return None


def get_total_minutes():
    data = load_data()
    return data.get("total_minutos", 0)


def get_current_session_start():
    data = load_data()
    for session in reversed(data["sesiones"]):
        if session["fin"] is None:
            return session
    return None


def get_config(key, default=None):
    data = load_data()
    return data.get("config", {}).get(key, default)


def set_config(key, value):
    data = load_data()
    if "config" not in data:
        data["config"] = {}
    data["config"][key] = value
    save_data(data)
