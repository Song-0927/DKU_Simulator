"""Classroom walkthrough from sophomore spring through junior fall."""
from tkinter import ttk

from .controller import GameController
from .model import Game, Student


def classroom_game():
    game = Game(Student(strongest_subject="INFOSCI", favorite_subject="MATH"))
    for courses in (("MATH 105",), ("CCORE 101", "COMPSCI 101"), ("COMPSCI 201",)):
        game.register(courses)
        for _ in range(2):
            game.advance_session({"study": 7, "leadership": 1, "rest": 2})
    game.exchange_semester = 5
    return game


class DemoController(GameController):
    def begin(self):
        self.game = classroom_game()
        self.window.title("Classroom Demo | DKU Life Simulator")
        self.route()

    def prefill_courses(self, selected, available):
        if self.game.semester == 4:
            selected.insert("end", "INFOSCI 102", "MATH 201")
            self.view.line("Sessions 1–6 are simulated. Your Duke exchange is booked for junior fall.")
        elif "ARTS 105" in available:
            selected.insert("end", "ARTS 105")

    def prefill_allocation(self, inputs):
        defaults = {"study": self.game.time_budget - 4, "research": 1, "leadership": 1, "rest": 2}
        for name, units in defaults.items():
            inputs[name].set(units)

    def result_actions(self, result):
        if result.session != 10:
            return super().result_actions(result)
        self.view.line(f"Demo complete • {self.game.major}")
        self.view.line(f"Duke exchange complete. Credits earned through semester 5: {self.game.tracked_credits:g}")
        actions = ttk.Frame(self.view.body)
        actions.pack(fill="x")
        self.view.button(actions, "View My Resume", self.show_resume).pack(side="left")
        self.view.button(actions, "Close demo", self.window.destroy).pack(side="left", padx=6)
        self.planner_button(actions)
