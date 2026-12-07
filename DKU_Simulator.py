import tkinter as tk
from tkinter import messagebox

class Student:
    def __init__(self, follow_through_rate):
        self.follow_through_rate = follow_through_rate
        self.total_effective_study = 0.0
        self.activity_totals = {"study": 0, "research": 0, "leadership": 0, "rest": 0}
        self.milestones = {}
    def effective_study_time(self, allocated_time):
        return allocated_time * self.follow_through_rate
    def adjust_follow_through_rate(self, change):
        new_rate = round(self.follow_through_rate + change, 2)
        self.follow_through_rate = max(0.0, min(new_rate, 1.0))
    def record_activities(self, allocation, session):
        rules = {
            "study": (48, "Dedicated Scholar"),
            "research": (40, "Emerging Researcher"),
            "leadership": (32, "Campus Organizer"),
            "rest": (40, "Power Bank"),
        }
        messages = []

        for activity, (threshold, title) in rules.items():
            self.activity_totals[activity] += allocation.get(activity, 0)
            total = self.activity_totals[activity]

            if total >= threshold and title not in self.milestones:
                self.milestones[title] = session
                messages.append(
                    f"Congratulations! You earned the '{title}' milestone "
                    f"in session {session} after spending {total} time units "
                    f"on {activity}."
                )

        return messages    

class Game:
    def __init__(self, student, base_budget = 10, total_sessions = 16):
        self.student = student
        self.session = 1
        self.base_budget = base_budget
        self.total_sessions = total_sessions
    def validate_allocation(self, allocation): # allocation is a dictionary of time allocated to different aspects
        sum = 0
        for activity, time in allocation.items():
            if time < 0:
                raise ValueError(f'What can you do in your {time} time unit(s) for your {activity}??')
            sum += time
        if sum < self.base_budget:
            raise ValueError(
                f'I would suggest you make the most of your {self.base_budget} time budget.\n'
                f'Time means money. Please allocate {self.base_budget - sum} more time unit(s) to get your tuition back!')
        if sum > self.base_budget:
                    raise ValueError(
                        f'You need to defeat Doctor Strange to get the Time Gem to experience your {sum} time-unit life.\n'
                        f'Otherwise, please allocate exactly {self.base_budget} time units!')
    def advance_session(self, allocation):
        if self.session > self.total_sessions:
                raise ValueError(f'You must be crazy that you want to experience one more session after graduation...')
        self.validate_allocation(allocation)
        study_time = allocation.get('study', 0)
        effective_study = self.student.effective_study_time(study_time)
        self.student.total_effective_study += effective_study
        messages = self.student.record_activities(allocation, self.session)
        self.session += 1
        return effective_study, messages

def ask_follow_through_rate():
    rates = {'1': 0.90, '2': 0.75, '3': 0.60}
    print('Think about your last seven-week session.')
    print('How much of your planed study time did you actually complete?')
    print('1. About 90%')
    print('2. About 75%')
    print('3. About 60%')
    while True:
        choice = input("Enter your choice (1-3): ").strip()
        if choice in rates:
            return rates[choice]
        print('Please enter 1, 2, or 3.')

def reflect_on_session(student):
    changes = {'1': 0.05, '2': 0.00, '3': -0.05}

    print("How well did you follow your study plan this session?")
    print("1. Better than usual")
    print("2. About the same")
    print("3. Worse than usual")

    while True:
        choice = input("Enter your choice (1-3): ").strip()
        if choice in changes:
            student.adjust_follow_through_rate(changes[choice])
            break
        print("Please enter 1, 2, or 3.")

    print(f"Next session's follow-through rate: {student.follow_through_rate:.0%}")

def ask_allocation(budget):
    print(f"Allocate exactly {budget} time units for 4 categories: Study, Research, Leadership, and Rest")
    allocation = {}
    for activity in ("study", "research", "leadership", "rest"):
        while True:
            try:
                allocation[activity] = int(input(f"{activity.capitalize()}: "))
                break
            except ValueError:
                print("Please enter a whole number.")

    return allocation

def run_test():
    starting_rate = ask_follow_through_rate()
    game = Game(Student(starting_rate), total_sessions = 3)
    print(f'Starting follow-through rate: {starting_rate:.0%}')
    while game.session <= game.total_sessions:
        session = game.session
        print(f"\nSession {session}")
        allocation = ask_allocation(game.base_budget)

        try:
            earned, messages = game.advance_session(allocation)
        except ValueError as e:
            print(e)
            continue

        print(f"Session {session} | Effective study: {earned}")

    while game.session <= game.total_sessions:
        session = game.session
        earned, messages = game.advance_session(allocation)
        print(f"Session {session} | Effective study: {earned}")

        for message in messages:
            print(message)

        if messages:
            messagebox.showinfo("Session Milestones", "\n".join(messages))

        if game.session <= game.total_sessions:
            reflect_on_session(game.student)

    print("Milestone record:", game.student.milestones)

run_test()
