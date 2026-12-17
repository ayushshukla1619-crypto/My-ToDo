"""
Modern To-Do List App
---------------------
Pure Python, no external modules (uses only the standard library).
Features: add tasks, mark as completed, delete tasks, gradient background,
resizable layout, and automatic saving to tasks.json.

Run:  python todo_app.py
"""

import json
import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import font as tkfont

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")

# ---------- Colors ----------
BG_TOP = "#667eea"
BG_BOTTOM = "#764ba2"
CARD = "#ffffff"
ACCENT = "#6c63ff"
ACCENT_HOVER = "#5a52e0"
ROW_BG = "#f6f7ff"
TEXT = "#2d3047"
MUTED = "#a0a4b8"
DANGER = "#ff6b6b"
DANGER_DIM = "#d0d3e0"
INPUT_BG = "#f1f3ff"
INPUT_BORDER = "#e0e4ff"


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def blend(c1, c2, t):
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return "#{:02x}{:02x}{:02x}".format(
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


class TodoApp:
    def __init__(self, root):
        self.root = root
        root.title("My Tasks")
        root.geometry("480x720")
        root.minsize(320, 480)

        self.tasks = self.load_tasks()
        self.text_labels = []

        # Fonts
        self.f_title = tkfont.Font(family="Segoe UI", size=24, weight="bold")
        self.f_sub = tkfont.Font(family="Segoe UI", size=10)
        self.f_text = tkfont.Font(family="Segoe UI", size=12)
        self.f_done = tkfont.Font(family="Segoe UI", size=12, overstrike=True)
        self.f_icon = tkfont.Font(family="Segoe UI", size=15, weight="bold")

        # Gradient background canvas
        self.canvas = tk.Canvas(root, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)

        # White card in the middle
        self.card = tk.Frame(self.canvas, bg=CARD)
        self.card_win = self.canvas.create_window(0, 0, window=self.card, anchor="center")

        self.build_ui()
        self.canvas.bind("<Configure>", self.on_resize)
        self.render_tasks()

    # ---------- Storage ----------
    def load_tasks(self):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [
                {"text": str(t["text"]), "done": bool(t.get("done", False))}
                for t in data
            ]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def save_tasks(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.tasks, f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    # ---------- UI ----------
    def build_ui(self):
        header = tk.Frame(self.card, bg=CARD)
        header.pack(fill="x", padx=24, pady=(24, 8))

        tk.Label(header, text="My Tasks", font=self.f_title,
                 bg=CARD, fg=TEXT, anchor="w").pack(fill="x")
        tk.Label(header, text=datetime.now().strftime("%A, %d %B"),
                 font=self.f_sub, bg=CARD, fg=MUTED, anchor="w").pack(fill="x")

        # Input row
        input_row = tk.Frame(self.card, bg=CARD)
        input_row.pack(fill="x", padx=24, pady=(12, 6))

        self.entry = tk.Entry(
            input_row, font=self.f_text, bg=INPUT_BG, fg=TEXT,
            relief="flat", insertbackground=TEXT,
            highlightthickness=2, highlightbackground=INPUT_BORDER,
            highlightcolor=ACCENT,
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=9)
        self.entry.bind("<Return>", lambda e: self.add_task())
        self.entry.focus_set()

        add_btn = tk.Label(input_row, text="+", font=self.f_icon, bg=ACCENT,
                           fg="white", width=3, cursor="hand2")
        add_btn.pack(side="left", fill="y", padx=(10, 0))
        add_btn.bind("<Button-1>", lambda e: self.add_task())
        add_btn.bind("<Enter>", lambda e: add_btn.config(bg=ACCENT_HOVER))
        add_btn.bind("<Leave>", lambda e: add_btn.config(bg=ACCENT))

        # Counter
        self.counter = tk.Label(self.card, text="", font=self.f_sub,
                                bg=CARD, fg=MUTED, anchor="w")
        self.counter.pack(fill="x", padx=26, pady=(8, 4))

        # Scrollable list
        list_wrap = tk.Frame(self.card, bg=CARD)
        list_wrap.pack(fill="both", expand=True, padx=(24, 12), pady=(0, 20))

        self.list_canvas = tk.Canvas(list_wrap, bg=CARD, highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(list_wrap, orient="vertical",
                                 command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=scrollbar.set)
        self.list_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.list_frame = tk.Frame(self.list_canvas, bg=CARD)
        self.list_win = self.list_canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw")

        self.list_frame.bind(
            "<Configure>",
            lambda e: self.list_canvas.configure(
                scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>", self.on_list_resize)

        # Mouse wheel scrolling
        self.root.bind_all("<MouseWheel>", self.on_mousewheel)
        self.root.bind_all("<Button-4>", lambda e: self.list_canvas.yview_scroll(-1, "units"))
        self.root.bind_all("<Button-5>", lambda e: self.list_canvas.yview_scroll(1, "units"))

    def on_mousewheel(self, event):
        if sys.platform == "darwin":
            step = -event.delta
        else:
            step = -int(event.delta / 120)
        self.list_canvas.yview_scroll(step, "units")

    def on_list_resize(self, event):
        self.list_canvas.itemconfig(self.list_win, width=event.width)
        for lbl in self.text_labels:
            lbl.config(wraplength=max(event.width - 120, 80))

    def on_resize(self, event):
        w, h = event.width, event.height
        self.draw_gradient(w, h)
        card_w = min(460, w - 32)
        card_h = max(320, h - 48)
        self.canvas.coords(self.card_win, w / 2, h / 2)
        self.canvas.itemconfig(self.card_win, width=card_w, height=card_h)

    def draw_gradient(self, w, h):
        self.canvas.delete("bg")
        step = 3
        for y in range(0, h, step):
            color = blend(BG_TOP, BG_BOTTOM, y / max(h, 1))
            self.canvas.create_rectangle(0, y, w, y + step, fill=color,
                                         outline="", tags="bg")
        self.canvas.tag_lower("bg")

    # ---------- Task actions ----------
    def add_task(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.tasks.insert(0, {"text": text, "done": False})
        self.entry.delete(0, "end")
        self.save_tasks()
        self.render_tasks()
        self.list_canvas.yview_moveto(0)

    def toggle_task(self, index):
        self.tasks[index]["done"] = not self.tasks[index]["done"]
        self.save_tasks()
        self.render_tasks()

    def delete_task(self, index):
        del self.tasks[index]
        self.save_tasks()
        self.render_tasks()

    # ---------- Rendering ----------
    def render_tasks(self):
        for child in self.list_frame.winfo_children():
            child.destroy()
        self.text_labels = []

        remaining = sum(1 for t in self.tasks if not t["done"])
        if self.tasks:
            self.counter.config(
                text=f"{remaining} remaining  •  {len(self.tasks) - remaining} completed")
        else:
            self.counter.config(text="")

        if not self.tasks:
            tk.Label(self.list_frame, text="No tasks yet.\nAdd one above ✨",
                     font=self.f_text, bg=CARD, fg=MUTED,
                     justify="center").pack(pady=50, fill="x")
            return

        wrap = max(self.list_canvas.winfo_width() - 120, 80)

        for i, task in enumerate(self.tasks):
            done = task["done"]

            row = tk.Frame(self.list_frame, bg=ROW_BG)
            row.pack(fill="x", pady=4, padx=(0, 4))

            check = tk.Label(row, text="✔" if done else "○", font=self.f_icon,
                             bg=ROW_BG, fg=ACCENT if done else MUTED,
                             cursor="hand2", width=2)
            check.pack(side="left", padx=(10, 4), pady=10)
            check.bind("<Button-1>", lambda e, i=i: self.toggle_task(i))

            lbl = tk.Label(row, text=task["text"],
                           font=self.f_done if done else self.f_text,
                           bg=ROW_BG, fg=MUTED if done else TEXT,
                           anchor="w", justify="left", wraplength=wrap,
                           cursor="hand2")
            lbl.pack(side="left", fill="x", expand=True, pady=10)
            lbl.bind("<Button-1>", lambda e, i=i: self.toggle_task(i))
            self.text_labels.append(lbl)

            delete = tk.Label(row, text="✕", font=self.f_icon, bg=ROW_BG,
                              fg=DANGER_DIM, cursor="hand2", width=2)
            delete.pack(side="right", padx=(4, 10))
            delete.bind("<Button-1>", lambda e, i=i: self.delete_task(i))
            delete.bind("<Enter>", lambda e, d=delete: d.config(fg=DANGER))
            delete.bind("<Leave>", lambda e, d=delete: d.config(fg=DANGER_DIM))


def main():
    root = tk.Tk()
    TodoApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
