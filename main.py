import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
import winreg
import threading
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ImageTk
import pystray

from storage import (
    get_total_minutes, get_last_completed_session,
    get_current_session_start, DATA_FILE, load_data,
    get_config, set_config
)
from tracker import MinecraftTracker
from export_excel import export_to_excel


BG = "#1e1e1e"
BG2 = "#2d2d2d"
FG = "#ffffff"
FG2 = "#aaaaaa"
ACCENT = "#55aaff"
RED = "#ff5555"
GREEN = "#50fa7b"
FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_LARGE = ("Segoe UI", 32, "bold")
FONT_MEDIUM = ("Segoe UI", 14)
FONT_SMALL = ("Segoe UI", 9)

REG_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_NAME = "McTracker"


def format_minutos(minutos):
    if minutos is None:
        return "0 minutes"
    h = minutos // 60
    m = minutos % 60
    if h > 0 and m > 0:
        return f"{h} h {m} m"
    if h > 0:
        return f"{h} h"
    if m > 0:
        return f"{m}"
    return "0 m"


class MinToTrayTk(tk.Tk):
    def iconify(self):
        self.withdraw()


class McTrackerApp:
    def __init__(self):
        self.root = MinToTrayTk()
        self.root.title("Mc-Tracker")
        #self.root.geometry("380x480")
        self.root.geometry("380x620")
        self.root.resizable(False, False)
        self.root.configure(bg=BG)

        self.icon_img = self._generate_icon()
        self._set_window_icon()

        self.tray_icon = None
        self._setup_tray()

        self.auto_start_var = tk.BooleanVar(value=self._is_auto_start())
        self.minimize_start_var = tk.BooleanVar(value=get_config("minimize_start", False))
        self.minimize_close_var = tk.BooleanVar(value=get_config("minimize_on_close", False))

        self._build_ui()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.tracker = MinecraftTracker(
            on_minecraft_open=self._on_game_start,
            on_minecraft_close=self._on_game_end
        )
        self.tracker.start()

        self._running = True
        self._update_ui_loop()

        if self.minimize_start_var.get():
            self.root.after(500, self._start_minimized)

    def _generate_icon(self):
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        cx, cy = size // 2, size // 2
        r = size // 2 - 3
        draw.polygon([
            (cx, cy - r),
            (cx + r, cy),
            (cx, cy + r),
            (cx - r, cy)
        ], fill="#55aaff", outline="#88ccff", width=2)

        r2 = r // 2
        draw.polygon([
            (cx, cy - r2),
            (cx + r2, cy),
            (cx, cy + r2),
            (cx - r2, cy)
        ], fill="#88ccff")

        try:
            font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 11)
            draw.text((cx, cy + r + 8), "MT", fill="#ffffff", font=font, anchor="mt")
        except Exception:
            pass

        return img

    def _set_window_icon(self):
        icon_copy = self.icon_img.resize((32, 32), Image.NEAREST)
        photo = ImageTk.PhotoImage(icon_copy)
        self.root.iconphoto(True, photo)
        self._tk_icon = photo

    def _setup_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem("Show", self._on_tray_show),
            pystray.MenuItem("Quit", self._on_tray_quit)
        )
        self.tray_icon = pystray.Icon("McTracker", self.icon_img, "Mc-Tracker", menu)
        t = threading.Thread(target=self.tray_icon.run, daemon=True)
        t.start()

    def _on_tray_show(self, icon, item):
        self.root.after(0, self._show_window)

    def _on_tray_quit(self, icon, item):
        self.root.after(0, self._quit_app)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _build_ui(self):
        main = tk.Frame(self.root, bg=BG)
        main.pack(fill="both", expand=True, padx=20, pady=20)

        header_frame = tk.Frame(main, bg=BG)
        header_frame.pack(fill="x")

        tk.Label(
            header_frame, text="⛏ Mc-Tracker", font=("Segoe UI", 18, "bold"),
            fg=ACCENT, bg=BG
        ).pack(anchor="w")

        self.status_label = tk.Label(
            header_frame, text="● Starting...", font=FONT_SMALL,
            fg=FG2, bg=BG
        )
        self.status_label.pack(anchor="w", pady=(2, 0))

        sep = tk.Frame(main, height=1, bg=BG2)
        sep.pack(fill="x", pady=15)

        total_frame = tk.Frame(main, bg=BG2, relief="flat", highlightbackground=BG2, highlightthickness=0)
        total_frame.pack(fill="x", pady=5, ipady=10)
        self._add_rounded_bg(total_frame, BG2)

        tk.Label(
            total_frame, text="TOTAL TIME", font=FONT_SMALL,
            fg=FG2, bg=BG2
        ).pack(anchor="center", pady=(10, 0))

        self.total_label = tk.Label(
            total_frame, text="0h 00m", font=FONT_LARGE,
            fg=ACCENT, bg=BG2
        )
        self.total_label.pack(anchor="center", pady=(0, 10))

        sep2 = tk.Frame(main, height=1, bg=BG2)
        sep2.pack(fill="x", pady=15)

        tk.Label(
            main, text="LAST SESSION", font=FONT_SMALL,
            fg=FG2, bg=BG
        ).pack(anchor="w")

        self.last_frame = tk.Frame(main, bg=BG2)
        self.last_frame.pack(fill="x", pady=(5, 0), ipady=8)

        self.last_date_label = tk.Label(
            self.last_frame, text="—", font=FONT_MEDIUM,
            fg=FG, bg=BG2
        )
        self.last_date_label.pack(anchor="center", pady=(8, 0))

        self.last_duration_label = tk.Label(
            self.last_frame, text="—", font=FONT_BOLD,
            fg=ACCENT, bg=BG2
        )
        self.last_duration_label.pack(anchor="center")

        self.last_time_label = tk.Label(
            self.last_frame, text="", font=FONT_SMALL,
            fg=FG2, bg=BG2
        )
        self.last_time_label.pack(anchor="center", pady=(0, 8))

        sep3 = tk.Frame(main, height=1, bg=BG2)
        sep3.pack(fill="x", pady=15)

        btn_frame = tk.Frame(main, bg=BG)
        btn_frame.pack(fill="x")

        self._create_button(btn_frame, "🔄 Refresh", self._refresh, GREEN)
        self._create_button(btn_frame, "📋 Log", self._open_log, ACCENT)
        self._create_button(btn_frame, "📊 Excel", self._export_excel, "#ffb86c")

        auto_frame = tk.Frame(main, bg=BG)
        auto_frame.pack(fill="x", pady=(15, 0))

        cb = tk.Checkbutton(
            auto_frame, text="Start with Windows",
            variable=self.auto_start_var,
            command=self._toggle_auto_start,
            font=FONT, fg=FG, bg=BG, selectcolor=BG,
            activebackground=BG, activeforeground=FG,
            highlightthickness=0
        )
        cb.pack(anchor="w")

        cb2 = tk.Checkbutton(
            auto_frame, text="Start minimized to tray",
            variable=self.minimize_start_var,
            command=self._toggle_minimize_start,
            font=FONT, fg=FG, bg=BG, selectcolor=BG,
            activebackground=BG, activeforeground=FG,
            highlightthickness=0
        )
        cb2.pack(anchor="w", pady=(5, 0))

        cb3 = tk.Checkbutton(
            auto_frame, text="Minimize to tray on close",
            variable=self.minimize_close_var,
            command=self._toggle_minimize_on_close,
            font=FONT, fg=FG, bg=BG, selectcolor=BG,
            activebackground=BG, activeforeground=FG,
            highlightthickness=0
        )
        cb3.pack(anchor="w", pady=(5, 0))

        footer = tk.Frame(main, bg=BG)
        footer.pack(side="bottom", fill="x", pady=(10, 0))

        tk.Label(
            footer, text="by ", font=("Segoe UI", 8),
            fg=FG2, bg=BG
        ).pack(side="left")

        donate_link = tk.Label(
            footer, text="C4miloN",
            font=("Segoe UI", 8, "underline"), fg=ACCENT, bg=BG,
            cursor="hand2"
        )
        donate_link.pack(side="left")
        donate_link.bind("<Button-1>", lambda e: self._open_profile())

        tk.Label(
            footer, text="  |  ", font=("Segoe UI", 8),
            fg=FG2, bg=BG
        ).pack(side="left")

        donate_link2 = tk.Label(
            footer, text="☕ Donate",
            font=("Segoe UI", 8, "underline"), fg=ACCENT, bg=BG,
            cursor="hand2"
        )
        donate_link2.pack(side="left")
        donate_link2.bind("<Button-1>", lambda e: self._open_donate())

    def _add_rounded_bg(self, frame, color):
        frame.config(highlightbackground=color, highlightcolor=color)

    def _create_button(self, parent, text, command, color):
        btn = tk.Button(
            parent, text=text, font=FONT_BOLD,
            fg="#ffffff", bg=color,
            activebackground=color, activeforeground="#ffffff",
            relief="flat", bd=0, padx=15, pady=6,
            cursor="hand2", command=command
        )
        btn.pack(side="left", padx=(0, 10))
        return btn

    def _update_ui_loop(self):
        if not self._running:
            return
        self._update_display()
        self.root.after(1000, self._update_ui_loop)

    def _update_display(self):
        total = get_total_minutes()
        self.total_label.config(text=format_minutos(total))

        last = get_last_completed_session()
        if last:
            d = last["duracion_minutos"]
            self.last_date_label.config(text=last["fecha"])
            self.last_duration_label.config(text=format_minutos(d))
            self.last_time_label.config(text=f"{last['inicio']} → {last['fin']}")
        else:
            self.last_date_label.config(text="No sessions yet")
            self.last_duration_label.config(text="—")
            self.last_time_label.config(text="")

        current = get_current_session_start()
        if current:
            self.status_label.config(text="● Playing now", fg=GREEN)
            self.root.title("🎮 Mc-Tracker — Playing Minecraft")
        elif self.tracker.playing:
            self.status_label.config(text="● Playing now", fg=GREEN)
            self.root.title("🎮 Mc-Tracker — Playing Minecraft")
        else:
            self.status_label.config(text="● Monitoring", fg=FG2)
            self.root.title("⛏ Mc-Tracker")

    def _on_game_start(self):
        self.root.after(0, self._update_display)

    def _on_game_end(self):
        self.root.after(0, self._update_display)

    def _refresh(self):
        self._update_display()

    def _open_log(self):
        if os.path.exists(DATA_FILE):
            os.startfile(DATA_FILE)

    def _export_excel(self):
        try:
            path = export_to_excel(DATA_FILE)
        except ValueError as e:
            messagebox.showwarning("📊 Export to Excel", str(e), parent=self.root)
            return
        except Exception as e:
            messagebox.showerror(
                "📊 Export to Excel", f"An error occurred while exporting:\n{e}",
                parent=self.root
            )
            return
        try:
            os.startfile(path)
        except OSError:
            pass
        messagebox.showinfo(
            "📊 Export to Excel",
            f"Report generated successfully:\n{path}",
            parent=self.root
        )

    def _open_donate(self):
        import webbrowser
        webbrowser.open("https://www.paypal.com/paypalme/c4milon")
        
    def _open_profile(self):
        import webbrowser
        webbrowser.open("https://x.com/C4miloN")

    def _toggle_auto_start(self):
        enabled = self.auto_start_var.get()
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0,
                             winreg.KEY_SET_VALUE)
        try:
            if enabled:
                exe_path = sys.executable
                if not getattr(sys, 'frozen', False):
                    exe_path = os.path.abspath(sys.argv[0])
                winreg.SetValueEx(key, REG_NAME, 0, winreg.REG_SZ, exe_path)
            else:
                try:
                    winreg.DeleteValue(key, REG_NAME)
                except FileNotFoundError:
                    pass
        finally:
            winreg.CloseKey(key)

    def _toggle_minimize_start(self):
        set_config("minimize_start", self.minimize_start_var.get())

    def _toggle_minimize_on_close(self):
        set_config("minimize_on_close", self.minimize_close_var.get())

    def _start_minimized(self):
        self.root.withdraw()

    def _is_auto_start(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY, 0,
                                 winreg.KEY_READ)
            try:
                winreg.QueryValueEx(key, REG_NAME)
                return True
            except FileNotFoundError:
                return False
            finally:
                winreg.CloseKey(key)
        except Exception:
            return False

    def _on_close(self):
        if self.minimize_close_var.get():
            self.root.withdraw()
        else:
            self._quit_app()

    def _quit_app(self):
        self._running = False
        self.tracker.stop()
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.quit()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = McTrackerApp()
    app.run()
