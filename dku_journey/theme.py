"""Parchment artwork and the home menu."""
from pathlib import Path
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk

ART = Path(__file__).with_name("art")
PAPER = "#f4dfb5"
INK = "#39271d"


def artwork(parent, name):
    return tk.PhotoImage(master=parent, file=str(ART / name))


def install_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=PAPER, foreground=INK)
    style.configure("Treeview", background="#fff5df", fieldbackground="#fff5df")
    style.map("Treeview", background=[("selected", "#584638")],
              foreground=[("selected", "white")])
    style.configure("Menu.TButton", font=("Georgia", 15, "bold"), padding=(18, 8))


def paper_window(window):
    sheet = tk.Label(window, bd=0, background=PAPER)
    sheet.art = artwork(window, "parchment.png")
    sheet.configure(image=sheet.art)
    sheet.place(relwidth=1, relheight=1)
    sheet.lower()


def menu(root, open_game, open_planner, open_demo):
    canvas = tk.Canvas(root, width=768, height=512, highlightthickness=0)
    canvas.pack()
    canvas.background = artwork(root, "home.png")
    canvas.create_image(0, 0, anchor="nw", image=canvas.background)
    canvas.create_text(384, 100, text="DKU Undergraduate Journey",
                       font=("Georgia", 30, "bold"), fill=INK)
    for x, title, action in [(246, "Start Simulator", open_game),
                             (520, "Open Major Planner", open_planner)]:
        button = ttk.Button(canvas, text=title, command=action, style="Menu.TButton")
        canvas.create_window(x, 176, window=button)
    canvas.hat = artwork(root, "hat.png").subsample(2)
    cap = canvas.create_image(650, 153, image=canvas.hat)
    canvas.tag_bind(cap, "<Button-1>", lambda event: open_planner())
    demo = ttk.Button(canvas, text="Classroom Demo", command=open_demo)
    canvas.create_window(384, 225, window=demo)
    return canvas


class MenuMusic:
    def __init__(self, root, canvas):
        self.root = root
        self.player = shutil.which("afplay")
        self.process = None
        self.timer = None
        if self.player:
            self.button = ttk.Button(canvas, command=self.toggle)
            canvas.create_window(728, 34, anchor="e", window=self.button)
            self.toggle()

    def toggle(self):
        if self.process is None:
            self.process = subprocess.Popen([self.player, "-v", "0.28", str(ART / "theme.mp3")])
            self.button.configure(text="Mute music")
            self.timer = self.root.after(1000, self.check)
        else:
            self.stop()
            self.button.configure(text="Play music")

    def check(self):
        self.timer = None
        if self.process.poll() is None:
            self.timer = self.root.after(1000, self.check)
        elif self.process.returncode == 0:
            self.process = None
            self.toggle()
        else:
            self.process = None
            self.button.configure(text="Play music")

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
            self.process.wait()
            self.process = None
