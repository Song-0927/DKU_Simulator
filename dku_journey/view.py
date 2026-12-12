"""Tkinter widgets and rendering. Model changes are handled by controllers."""

import tkinter as tk
from tkinter import ttk

from .catalog import ALIASES, COURSES, MAJORS, TOTAL_SEMESTERS
from .theme import artwork, paper_window
from .model import ACTIVITY_LABELS, ATTRIBUTE_NAMES

class CourseTable(ttk.Frame):
    def __init__(self, parent, codes, status=None, height=13):
        super().__init__(parent)
        self.codes = tuple(sorted(codes))
        self.status = status
        self.query = tk.StringVar(master=self)
        self.search_terms = {code: COURSES[code].label.casefold() for code in self.codes}
        for alias, code in ALIASES.items():
            if code in self.search_terms and code != alias:
                self.search_terms[code] += " " + alias.casefold()

        search = ttk.Frame(self)
        search.pack(fill="x", pady=(0, 8))
        ttk.Label(search, text="Search by course code or name").pack(side="left", padx=(0, 8))
        ttk.Entry(search, textvariable=self.query).pack(side="left", fill="x", expand=True)

        columns = ("code", "title", "credits")
        if status is not None:
            columns += ("status",)
        self.rows = ttk.Treeview(self, columns=columns, show="headings", height=height, selectmode="browse")
        widths = {"code": 124, "title": 370, "credits": 64, "status": 98}
        for column in columns:
            self.rows.heading(column, text=column.title())
            self.rows.column(column, width=widths[column], minwidth=60, stretch=column == "title")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.rows.yview)
        self.rows.configure(yscrollcommand=scroll.set)
        self.rows.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.query.trace_add("write", lambda *_: self.refresh())
        self.refresh()

    def refresh(self):
        selected = self.selected()
        self.rows.delete(*self.rows.get_children())
        terms = self.query.get().casefold().split()
        for code in self.codes:
            course = COURSES[code]
            if not all(term in self.search_terms[code] for term in terms):
                continue
            values = (code, course.title, course.listed_credits)
            if self.status is not None:
                values += (self.status(code),)
            self.rows.insert("", "end", iid=code, values=values)
        if selected and self.rows.exists(selected):
            self.rows.selection_set(selected)

    def selected(self):
        selection = self.rows.selection()
        return selection[0] if selection else None

class PlannerView:
    def __init__(self, window, statuses):
        self.window = window
        window.title("DKU Major Planner")
        window.minsize(550, 470)
        paper_window(window)
        body = ttk.Frame(window, padding=10)
        body.pack(fill="both", expand=True, padx=18, pady=18)

        header = ttk.Frame(body)
        header.pack(fill="x")
        self.major = tk.StringVar(master=window, value=next(iter(MAJORS)))
        self.future_terms = tk.StringVar(master=window, value="4")
        ttk.Label(header, text="Major track").grid(row=0, column=0, sticky="w")
        self.major_box = ttk.Combobox(header, textvariable=self.major, values=tuple(MAJORS),
                                     state="readonly", width=48)
        self.major_box.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=2)
        ttk.Label(header, text="Future semesters").grid(row=1, column=0, sticky="w")
        self.term_box = ttk.Combobox(header, textvariable=self.future_terms, state="readonly",
                                    values=tuple(range(TOTAL_SEMESTERS + 1)), width=5)
        self.term_box.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=2)
        header.columnconfigure(1, weight=1)

        actions = ttk.Frame(body)
        actions.pack(fill="x", pady=8)
        self.hat = artwork(window, "hat.png").subsample(2)
        ttk.Label(actions, image=self.hat).pack(side="right")
        self.save = ttk.Button(actions, text="Save plan")
        self.save.pack(side="left")
        self.import_game = ttk.Button(actions, text="Copy current game")
        self.import_game.pack(side="left", padx=8)

        self.summary = ttk.Label(body, wraplength=550, justify="left")
        self.summary.pack(fill="x", pady=(0, 8))

        tabs = ttk.Notebook(body)
        tabs.pack(fill="both", expand=True)
        self.requirements = self.text_tab(tabs, "Requirements")
        self.recommendation = self.text_tab(tabs, "Recommended semesters")
        history = ttk.Frame(tabs, padding=8)
        tabs.add(history, text="Catalog and course history")
        buttons = ttk.Frame(history)
        buttons.pack(fill="x", pady=(0, 8))
        self.mark_done = ttk.Button(buttons, text="Completed")
        self.mark_active = ttk.Button(buttons, text="In progress")
        self.clear = ttk.Button(buttons, text="Clear status")
        for button in (self.mark_done, self.mark_active, self.clear):
            button.pack(side="left", padx=(0, 5))
        self.history = CourseTable(history, COURSES, statuses)
        self.history.pack(fill="both", expand=True)

    @staticmethod
    def text_tab(tabs, title):
        tab = ttk.Frame(tabs, padding=6)
        tabs.add(tab, text=title)
        box = tk.Text(tab, wrap="word", height=16, width=64, state="disabled")
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=box.yview)
        box.configure(yscrollcommand=scrollbar.set)
        box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return box

    @staticmethod
    def show_lines(box, lines):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", "\n".join(lines))
        box.configure(state="disabled")

class GameView:
    def __init__(self, window):
        self.window = window
        window.title("DKU Life Simulator")
        window.minsize(490, 440)
        paper_window(window)
        self.body = ttk.Frame(window, padding=12)
        self.body.pack(fill="both", expand=True, padx=18, pady=18)

    def page(self, title):
        for item in self.body.winfo_children():
            item.destroy()
        ttk.Label(self.body, text=title, font=("TkDefaultFont", 17, "bold")).pack(anchor="w", pady=(0, 10))

    def label(self, text):
        return ttk.Label(self.body, text=text, wraplength=540, justify="left")

    def line(self, text):
        self.label(text).pack(anchor="w", pady=(0, 7))

    def button(self, parent, text, action):
        return ttk.Button(parent, text=text, command=action)

    def profile(self):
        self.page("Student profile")
        self.line("What percent of your scheduled study time do you usually complete?")
        rate = ttk.Combobox(self.body, values=(60, 75, 90), state="readonly", width=6)
        rate.set(75)
        rate.pack(anchor="w", pady=(0, 12))
        self.line("What percent of your Recovery time goes to exercise?")
        percentage = ttk.Spinbox(self.body, from_=0, to=100, width=6)
        percentage.set(40)
        percentage.pack(anchor="w", pady=(0, 12))
        subjects = [""] + sorted({code.split()[0] for code in COURSES})
        choices = []
        for prompt in ("Strongest subject (15% less workload)", "Favorite subject (5% less workload)"):
            self.line(prompt)
            box = ttk.Combobox(self.body, values=subjects, state="readonly", width=18)
            box.pack(anchor="w", pady=(0, 8))
            choices.append(box)
        self.line("Both are optional. If they match, only the larger reduction applies.")
        return rate, percentage, *choices

    def attributes(self, student, changes=None):
        frame = ttk.Frame(self.body)
        frame.pack(fill="x", pady=(0, 8))
        for row, name in enumerate(ATTRIBUTE_NAMES):
            score = getattr(student, name)
            suffix = f"  ({changes[name]:+g})" if changes is not None else ""
            ttk.Label(frame, text=f"{name.title()}  {score:g}/100{suffix}", width=28).grid(
                row=row, column=0, sticky="w"
            )
            ttk.Progressbar(frame, value=score, maximum=100).grid(
                row=row, column=1, sticky="ew", padx=(6, 0), pady=2
            )
        frame.columnconfigure(1, weight=1)

    def allocation_fields(self, game):
        form = ttk.Frame(self.body)
        form.pack(fill="x", pady=4)
        inputs = {}
        for row, name in enumerate(game.activities):
            ttk.Label(form, text=ACTIVITY_LABELS[name]).grid(row=row, column=0, sticky="w", pady=2)
            number = ttk.Spinbox(form, from_=0, to=game.time_budget, width=6)
            number.set(0)
            number.grid(row=row, column=1, sticky="w", padx=10)
            inputs[name] = number
        return inputs

    def resume(self, sections, last_session, finished):
        window = tk.Toplevel(self.window)
        window.title("My Resume | DKU Undergraduate Journey")
        window.geometry("690x580")
        paper_window(window)
        body = ttk.Frame(window, padding=14)
        body.pack(fill="both", expand=True, padx=18, pady=18)
        title = "Four-year resume" if finished else "Classroom Demo • Resume in progress"
        ttk.Label(body, text=title, font=("Georgia", 19, "bold")).pack(anchor="w")
        ttk.Label(body, text=f"Simulated record through session {last_session}").pack(anchor="w", pady=6)
        ttk.Button(body, text="Back to results", command=window.destroy).pack(side="bottom", pady=6)
        box = tk.Text(body, wrap="word", background="#fff5df", foreground="#39271d",
                      padx=16, pady=10, borderwidth=0, font=("Helvetica", 13), spacing3=4)
        scrollbar = ttk.Scrollbar(body, command=box.yview)
        box.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        box.pack(fill="both", expand=True)
        box.tag_configure("heading", font=("Georgia", 15, "bold"), foreground="#794228", spacing1=10)
        for heading, lines in sections:
            box.insert("end", heading + "\n", "heading")
            box.insert("end", "\n".join(lines) + "\n")
        box.configure(state="disabled")
        window.bind("<Escape>", lambda event: window.destroy())
