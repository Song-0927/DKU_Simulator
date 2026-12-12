"""Application routing and event callbacks for the two independent windows."""

if __name__ == "__main__":
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from dku_journey.__main__ import main

    main()
    raise SystemExit

import random
import tkinter as tk
from tkinter import messagebox, ttk

from .catalog import (
    BULLETIN_YEAR, COMMON_CORE, COURSES, DEGREE_CHECKLIST, DUKE_DEGREE_CREDIT_REFERENCE, MAJORS,
    SIMULATION_COURSES, TOTAL_SEMESTERS,
)
from .theme import MenuMusic, install_theme, menu
from .model import Game, Student
from .planner import audit_major, core_for_term, credits, difficulty, missing_groups, recommend
from .resume import resume_sections
from .storage import load_plan, save_plan
from .view import CourseTable, GameView, PlannerView

def status_sets(statuses):
    completed = {code for code, status in statuses.items() if status == "Completed"}
    in_progress = {code for code, status in statuses.items() if status == "In progress"}
    return completed, in_progress

def audit_text(audit):
    if audit.future_terms == 0:
        return f"{audit.left} tracked major course(s) left. No future semesters."
    text = (
        f"{audit.left} tracked major course(s) left if in-progress courses pass. "
        f"Completed only: {audit.completed_only_left}.\n"
        f"Average per future semester: {audit.average:.2f} (rounded: {audit.rounded_average})."
    )
    if audit.warn:
        text += "\nWorkload alert: rounded average is at least 3."
    return text

class PlannerController:
    def __init__(self, window, get_game):
        self.window = window
        self.get_game = get_game
        self.statuses = {}
        self.view = PlannerView(window, lambda code: self.statuses.get(code, ""))
        try:
            restored = load_plan()
        except (OSError, ValueError) as error:
            messagebox.showwarning("Could not restore plan", str(error), parent=window)
            restored = None
        if restored:
            self.view.major.set(restored["major"])
            self.view.future_terms.set(str(restored["semesters_left"]))
            self.statuses.update(restored["courses"])
            self.view.history.refresh()
        self.saved = self.snapshot()
        self.view.save.configure(command=self.save)
        self.view.import_game.configure(command=self.copy_game)
        self.view.mark_done.configure(command=lambda: self.mark("Completed"))
        self.view.mark_active.configure(command=lambda: self.mark("In progress"))
        self.view.clear.configure(command=lambda: self.mark(""))
        for box in (self.view.term_box, self.view.major_box):
            box.bind("<<ComboboxSelected>>", self.refresh)
        window.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()

    def snapshot(self):
        return {
            "bulletin_year": BULLETIN_YEAR, "major": self.view.major.get(),
            "semesters_left": int(self.view.future_terms.get()), "courses": dict(self.statuses),
        }

    def mark(self, status):
        code = self.view.history.selected()
        if not code:
            messagebox.showinfo("Course history", "Select a course first.", parent=self.window)
            return
        if status:
            self.statuses[code] = status
        else:
            self.statuses.pop(code, None)
        self.view.history.refresh()
        self.refresh()

    def copy_game(self):
        game = self.get_game()
        if game is None:
            messagebox.showinfo("Course history", "Start the Simulator to copy a game.", parent=self.window)
            return
        if self.statuses and not messagebox.askyesno(
            "Copy game", "Replace the planner’s current course history with this game?",
            parent=self.window,
        ):
            return
        self.statuses.clear()
        self.statuses.update({code: "Completed" for code in game.completed})
        self.statuses.update({code: "In progress" for code in game.current_courses})
        last_accounted_term = game.semester if game.current_courses else game.semester - 1
        self.view.future_terms.set(str(max(0, TOTAL_SEMESTERS - last_accounted_term)))
        if game.major:
            self.view.major.set(game.major)
        self.view.history.refresh()
        self.refresh()

    def refresh(self, _event=None):
        state = self.snapshot()
        major = state["major"]
        future = state["semesters_left"]
        done, active = status_sets(state["courses"])
        audit = audit_major(major, done, active, future)
        plan = recommend(major, done, active, TOTAL_SEMESTERS + 1 - future)
        self.view.summary.configure(text=audit_text(audit))
        core = [code for code in COMMON_CORE.values() if code not in done | active]
        self.view.show_lines(self.view.requirements, [
            f"{major}", f"Bulletin {BULLETIN_YEAR}", "",
            *audit.lines, "",
            "Common Core remaining: " + (", ".join(core) if core else "covered"),
            f"Recorded catalog credits: {credits(done):g}. Duke degree reference: {DUKE_DEGREE_CREDIT_REFERENCE}.",
            "Review separately with an advisor:",
            *[f"• {item}" for item in DEGREE_CHECKLIST],
        ])
        schedule = []
        for term, codes in plan.semesters:
            schedule.extend((
                f"Semester {term} | {credits(codes):g} credits | workload {difficulty(codes):g}",
                ", ".join(codes) if codes else "No required course assigned.",
                "",
            ))
        if plan.unscheduled:
            schedule.append("Requirements still unscheduled: " + ", ".join(plan.unscheduled))
        if plan.blocked:
            schedule.append("Blocked by recorded prerequisite/conflict rules: " + ", ".join(plan.blocked))
        self.view.show_lines(self.view.recommendation, [
            "Suggested sequence for tracked major and Common Core courses.",
            "Uses encoded prerequisites and assumes modeled courses are available when eligible.",
            "Confirm live offerings and use the remaining room for your other degree requirements.",
            "In-progress courses are assumed to pass in this estimate.", "",
            *schedule,
        ])

    def save(self):
        draft = self.snapshot()
        try:
            save_plan(draft)
        except OSError as error:
            messagebox.showerror("Save plan", str(error), parent=self.window)
            return False
        self.saved = draft
        return True

    def close(self):
        if self.snapshot() != self.saved:
            answer = messagebox.askyesnocancel(
                "Unsaved changes", "Save this plan before closing?", parent=self.window)
            if answer is None or (answer and not self.save()):
                return False
        self.window.destroy()
        return True

class GameController:
    def __init__(self, window, open_planner):
        self.window = window
        self.open_planner = open_planner
        self.view = GameView(window)
        self.begin()

    def begin(self):
        self.game = None
        rate, percentage, strongest, favorite = self.view.profile()

        def start():
            try:
                self.game = Game(Student(
                    int(rate.get()) / 100, int(percentage.get()),
                    strongest_subject=strongest.get(), favorite_subject=favorite.get(),
                ))
            except ValueError:
                messagebox.showerror("Student profile", "Enter an exercise percentage from 0 to 100.",
                                     parent=self.window)
                return
            self.route()

        self.view.button(self.view.body, "Begin session 1", start).pack(anchor="w")

    def route(self):
        if self.game.finished:
            self.ending()
        elif self.game.session == 5 and self.game.exchange_semester is None:
            self.view.page("Plan your Duke exchange")
            self.view.line("Choose your junior-year semester at Duke. Each of its two sessions gives you 15 time units.")
            def choose(term):
                self.game.exchange_semester = term
                self.route()
            for term, season in ((5, "Fall"), (6, "Spring")):
                self.view.button(self.view.body, season, lambda term=term: choose(term)).pack(anchor="w", pady=4)
        elif self.game.needs_major:
            self.declaration()
        elif not self.game.current_courses:
            self.registration()
        elif "INFOSCI 102" in self.game.current_courses and not self.game.project_outcome:
            self.project_event()
        else:
            self.allocate()

    def project_event(self):
        view = self.view
        game = self.game
        view.page("INFOSCI 102 | The project inside the project")
        view.line("Your final project is DKU Undergraduate Journey. Yes, the game you are playing.")
        view.line("In this fictional scenario, Prof. Li notices missing AI disclosure on your homework. Play one round to appeal the warning.")
        moves = ("Rock", "Paper", "Scissors")

        def finish(outcome):
            game.project_outcome = outcome
            view.page("INFOSCI 102 | Project showcase")
            view.line(outcome)
            view.line("In real coursework, follow the course AI policy and disclose assistance.")
            view.button(view.body, "Continue to time allocation", self.route).pack(anchor="w")

        def decision(result):
            view.page("INFOSCI 102 | Final project decision")
            view.line(result)
            view.line("How will you build your simulator?")
            view.button(view.body, "Build it independently", lambda: finish(
                "Independent build: you explain your own code at the booth.")).pack(anchor="w", pady=6)
            view.button(view.body, "Use AI throughout without disclosure", lambda: play(0, 0)).pack(anchor="w")
            view.line("The second choice starts a best-of-three appeal. Losing caps your simulated grade at B if you pass.")

        def play(wins, losses, appeal=False, previous=""):
            view.page("INFOSCI 102 | Rock, Paper, Scissors")
            view.line("Homework appeal" if appeal else f"Final project appeal | You {wins} – {losses} Prof. Li")
            view.line(previous or "Choose your move. Ties are replayed.")

            def choose(move):
                opponent = random.choice(moves)
                recap = f"You played {move}. Prof. Li played {opponent}. "
                if move == opponent:
                    play(wins, losses, appeal, recap + "Tie! Try again.")
                    return
                won = (moves.index(move) - moves.index(opponent)) % 3 == 1
                if appeal:
                    decision(recap + ("Warning dismissed. Real life is rarely this generous!" if won
                                     else "Warning issued. You promise to take the final project seriously."))
                    return
                score = wins + int(won), losses + int(not won)
                if max(score) == 2:
                    game.project_grade_cap = not won
                    finish(recap + ("Appeal granted. No grade cap." if won else "Appeal lost. Simulated grade capped at B if you pass."))
                else:
                    play(*score, previous=recap)

            for move in moves:
                view.button(view.body, move, lambda choice=move: choose(choice)).pack(anchor="w", pady=4)

        view.button(view.body, "Play homework appeal", lambda: play(0, 0, True)).pack(anchor="w")

    def planner_button(self, parent):
        self.view.button(parent, "Open Major Planner", self.open_planner).pack(side="right")

    def declaration(self):
        game = self.game
        view = self.view
        view.page("Session 8 | Declare your major")
        view.line("Choose a track before starting this session. Compare options using the planner.")
        major = tk.StringVar(master=self.window, value=next(iter(MAJORS)))
        selector = ttk.Combobox(view.body, textvariable=major, values=tuple(MAJORS), state="readonly")
        selector.pack(fill="x", pady=(0, 8))
        summary = view.label("")
        summary.pack(anchor="w", pady=8)

        def update(_event=None):
            audit = audit_major(major.get(), game.completed, game.current_courses,
                                TOTAL_SEMESTERS - game.semester)
            summary.configure(text=audit_text(audit))

        def confirm():
            game.declare_major(major.get())
            self.route()

        selector.bind("<<ComboboxSelected>>", update)
        update()
        action = ttk.Frame(view.body)
        action.pack(fill="x")
        view.button(action, "Declare major", confirm).pack(side="left")
        self.planner_button(action)

    def prefill_courses(self, selected, available):
        if self.game.semester == 3 and "INFOSCI 102" in available:
            gaps = missing_groups("INFOSCI 102", self.game.completed)
            if gaps:
                required = " and ".join(" or ".join(group) for group in gaps)
                self.view.line(f"To take INFOSCI 102, first complete {required}.")
            else:
                selected.insert("end", "INFOSCI 102")

    def prefill_allocation(self, inputs):
        """Leave the regular game's time inputs at zero."""

    def registration(self):
        game = self.game
        view = self.view
        term = game.semester
        view.page(f"Semester {term} | Register for courses")
        if term == game.exchange_semester:
            messagebox.showinfo("Duke exchange", "Congratulations! Welcome to Duke. You have 15 time units in each session this semester.", parent=self.window)
        view.line("Build one timetable for this semester’s two sessions.")
        core = core_for_term(term, game.completed)
        available = SIMULATION_COURSES - game.completed
        table = CourseTable(view.body, available, height=9)
        table.pack(fill="both", expand=True)
        action = ttk.Frame(view.body)
        action.pack(fill="x", pady=6)
        selected = tk.Listbox(view.body, height=5, exportselection=False)
        selected.pack(fill="x")
        if core:
            selected.insert("end", core)
        self.prefill_courses(selected, available)
        summary = view.label("")
        summary.pack(anchor="w", pady=6)

        def update():
            codes = selected.get(0, "end")
            text = f"{credits(codes):g} credits | Workload {difficulty(codes):g}"
            text += f" | Personal workload {game.student.personal_workload(codes):.2f}"
            if core:
                text += f" | Common Core: {core}"
            if game.major:
                audit = audit_major(game.major, game.completed, codes, TOTAL_SEMESTERS - term)
                text += "\n" + audit_text(audit)
            summary.configure(text=text)

        def add():
            code = table.selected()
            if code and code not in selected.get(0, "end"):
                selected.insert("end", code)
                update()

        def remove():
            for index in reversed(selected.curselection()):
                if selected.get(index) != core:
                    selected.delete(index)
            update()

        def suggest():
            plan = recommend(game.major, game.completed, next_term=term)
            suggested = plan.semesters[0][1] if plan.semesters else ()
            if not suggested:
                messagebox.showinfo("Course suggestions", "No courses suggested for this semester.",
                                    parent=self.window)
                return
            current = selected.get(0, "end")
            if set(current) == set(suggested):
                return
            if current and not messagebox.askyesno(
                "Replace current courses?",
                "Current: " + ", ".join(current) + "\nSuggested: " + ", ".join(suggested)
                + "\n\nReplace your current selection?",
                parent=self.window,
            ):
                return
            selected.delete(0, "end")
            selected.insert("end", *suggested)
            update()

        def confirm():
            try:
                game.register(selected.get(0, "end"))
            except ValueError as error:
                messagebox.showerror("Registration", str(error), parent=self.window)
                return
            self.route()

        view.button(action, "Add selected course", add).pack(side="left")
        view.button(action, "Remove selected course", remove).pack(side="left", padx=6)
        table.rows.bind("<Double-1>", lambda _: add())
        if game.major:
            view.button(action, "Load suggested mix", suggest).pack(side="left")
        footer = ttk.Frame(view.body)
        footer.pack(fill="x")
        view.button(footer, "Confirm courses", confirm).pack(side="left")
        self.planner_button(footer)
        update()

    def allocate(self):
        game = self.game
        view = self.view
        view.page(f"Semester {game.semester} | Session {game.session}")
        if game.semester == game.exchange_semester:
            view.line("Duke exchange | 15 time units per session")
        view.line("Courses: " + ", ".join(game.current_courses))
        view.line(f"Workload: {difficulty(game.current_courses):g} → {game.student.personal_workload(game.current_courses):.2f} after subject adjustments")
        view.attributes(game.student)
        view.line(
            f"Allocate exactly {game.time_budget} time units. "
            f"{game.student.exercise_percent}% of Recovery is exercise. "
            f"Study target: {game.term_study_target():.2f} effective units."
        )
        if game.time_budget < game.base_budget:
            view.line("Fitness below 30 reduced this session’s budget by 1.")
        view.line(f"Study follow-through rate: {game.student.follow_through_rate:.0%}")
        inputs = view.allocation_fields(game)
        self.prefill_allocation(inputs)

        def submit():
            try:
                allocation = {name: int(field.get()) for name, field in inputs.items()}
                result = game.advance_session(allocation)
            except ValueError as error:
                messagebox.showerror("Session allocation", str(error), parent=self.window)
                return
            self.result(result)

        action = ttk.Frame(view.body)
        action.pack(fill="x", pady=10)
        view.button(action, "Finish session", submit).pack(side="left")
        self.planner_button(action)

    def result(self, result):
        view = self.view
        game = self.game
        view.page(f"Session {result.session} complete")
        view.attributes(game.student, result.changes)
        view.line(f"Effective study: {result.effective_study:.2f}. "
                  f"Rest: {result.rest:g}. Exercise: {result.exercise:g}.")
        if result.passed:
            view.line("Completed: " + ", ".join(result.passed))
        if result.failed:
            view.line("Credit pending a retake: " + ", ".join(result.failed))
        for message in result.messages:
            view.line(message)
        self.result_actions(result)

    def result_actions(self, result):
        game = self.game
        view = self.view
        if game.finished:
            view.button(view.body, "View summary", self.route).pack(anchor="w")
            return
        view.line("How well did you follow your study plan?")

        def reflect(change):
            game.student.reflect(change)
            self.route()

        buttons = ttk.Frame(view.body)
        buttons.pack(fill="x")
        for text, change in (("Better than usual", 0.05), ("About the same", 0), ("Worse than usual", -0.05)):
            view.button(buttons, text, lambda amount=change: reflect(amount)).pack(side="left")

    def show_resume(self):
        self.view.resume(resume_sections(self.game), self.game.session - 1, self.game.finished)

    def ending(self):
        game = self.game
        view = self.view
        view.page("Simulation summary")
        view.line(f"Duke exchange: semester {game.exchange_semester}")
        view.line(game.major)
        if game.project_outcome:
            view.line(game.project_outcome)
        view.attributes(game.student)
        audit = audit_major(game.major, game.completed, future_terms=0)
        view.line(audit_text(audit))
        core_count = len(set(COMMON_CORE.values()) & game.completed)
        view.line(f"Common Core complete: {core_count}/3. Recorded credits: {game.tracked_credits:g}.")
        view.line("Additional university and cohort-specific requirements need separate review.")
        if game.student.milestones:
            view.line("Milestones: " + ", ".join(
                f"{name} (SS{session})" for name, session in game.student.milestones.items()))
        actions = ttk.Frame(view.body)
        actions.pack(fill="x")
        view.button(actions, "View My Resume", self.show_resume).pack(side="left", padx=4)
        view.button(actions, "Close simulation", self.window.destroy).pack(side="left")
        self.planner_button(actions)

class App:
    def __init__(self, root):
        self.root = root
        self.planner = None
        self.simulator = None
        self.demo = None
        self.planner_source = None
        root.title("DKU Undergraduate Journey")
        root.resizable(False, False)
        install_theme(root)
        canvas = menu(root, self.open_game, self.open_planner, self.open_demo)
        self.music = MenuMusic(root, canvas)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def open_game(self):
        if self.simulator is None or not self.simulator.window.winfo_exists():
            window = tk.Toplevel(self.root)
            window.geometry("760x650")
            self.simulator = GameController(window, lambda: self.open_planner(self.simulator))
        else:
            self.show(self.simulator.window)
        self.planner_source = self.simulator

    def open_demo(self):
        if self.demo is None or not self.demo.window.winfo_exists():
            window = tk.Toplevel(self.root)
            window.geometry("790x700")
            from .demo import DemoController
            self.demo = DemoController(window, lambda: self.open_planner(self.demo))
        else:
            self.show(self.demo.window)
        self.planner_source = self.demo

    def open_planner(self, source=None):
        if source is not None:
            self.planner_source = source
        if self.planner is None or not self.planner.window.winfo_exists():
            window = tk.Toplevel(self.root)
            window.geometry("790x640")
            self.planner = PlannerController(window, self.current_game)
        else:
            self.show(self.planner.window)

    @staticmethod
    def show(window):
        window.deiconify()
        window.lift()
        window.focus_set()

    def current_game(self):
        for source in (self.planner_source, self.simulator, self.demo):
            if source is not None and source.window.winfo_exists() and source.game is not None:
                return source.game
        return None

    def close(self):
        if self.planner is not None and self.planner.window.winfo_exists():
            if not self.planner.close():
                return
        self.music.stop()
        self.root.destroy()
