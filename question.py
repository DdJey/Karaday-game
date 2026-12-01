# question.py
# Question object used by the board and the game

import random


# Stores one Jeopardy clue.
class Question:
    def __init__(self, category, clue, answer, points, options):
        self.category = category
        self.clue = clue
        self.answer = answer
        self.points = points
        self.options = options
        self.used = False
        self.is_daily_double = False
        self.point_multiplier = 1
        self.prepare_options()

    # Make options safe before showing them.
    def prepare_options(self):
        if self.options is None:
            self.options = []

        if self.answer not in self.options:
            # Sometimes AI may forget to put the answer in choices.
            self.options.append(self.answer)

        # Shuffle once when the question is created.
        random.shuffle(self.options)

    # Daily Double uses wager instead of normal points.
    def get_actual_points(self, wager=0):
        if self.is_daily_double:
            return wager * self.point_multiplier
        return self.points * self.point_multiplier

    # Check if selected option is correct.
    def check_answer(self, player_answer):
        # Assume the button text is already a valid option.
        clean_player_answer = player_answer.strip().lower()
        clean_answer = self.answer.strip().lower()

        return clean_player_answer == clean_answer

    # Mark this clue as finished.
    def mark_used(self):
        self.used = True

    # Let board check if cell is still clickable.
    def is_used(self):
        return self.used

    # Useful when printing generated questions.
    def get_display_text(self):
        # This is not required now, but useful for debugging.
        text = self.category + " | " + str(self.points) + " | " + self.clue
        return text