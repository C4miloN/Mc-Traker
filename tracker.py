import psutil
import threading
import time
from datetime import datetime
from storage import start_session, end_session, has_open_session

PROCESS_NAME = "javaw.exe"

CHECK_INTERVAL = 60


def is_minecraft_running():
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and proc.info["name"].lower() == PROCESS_NAME:
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False


class MinecraftTracker:
    def __init__(self, on_minecraft_open=None, on_minecraft_close=None):
        self.running = False
        self.playing = False
        self.thread = None
        self.on_minecraft_open = on_minecraft_open
        self.on_minecraft_close = on_minecraft_close

    def start(self):
        if has_open_session():
            end_session(datetime.now())

        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False

    def _run(self):
        self.playing = is_minecraft_running()
        if self.playing:
            start_session(datetime.now())
            if self.on_minecraft_open:
                self.on_minecraft_open()

        while self.running:
            time.sleep(CHECK_INTERVAL)
            now_playing = is_minecraft_running()

            if now_playing and not self.playing:
                self.playing = True
                start_session(datetime.now())
                if self.on_minecraft_open:
                    self.on_minecraft_open()
            elif not now_playing and self.playing:
                self.playing = False
                end_session(datetime.now())
                if self.on_minecraft_close:
                    self.on_minecraft_close()
