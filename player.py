# player.py
# Player and power-up classes

import random


# Basic power-up parent class.
class Powerup:
    def __init__(self, name):
        self.name = name
        self.count = 1

    # Reduce count when the power-up is used.
    def use(self, *args, **kwargs):
        if self.count > 0:
            self.count -= 1
            return True

        return False


# Removes one wrong option.
class Strike(Powerup):
    def __init__(self):
        super().__init__("Strike")

    def use(self, question):
        if super().use():
            return True

        return False


# Gives more answer time.
class ExtraTime(Powerup):
    def __init__(self):
        super().__init__("Extra Time")

    def use(self, game):
        if super().use():
            game.answer_time_limit += 5000
            return True

        return False


# Doubles one clue's points.
class PointDoubler(Powerup):
    def __init__(self):
        super().__init__("Point Doubler")

    def use(self, question):
        if super().use():
            question.point_multiplier = 2
            return True

        return False


# Base player class.
class Player:
    def __init__(self, name):
        self.name = name
        self.score = 0

        self.powerups = [Strike(), ExtraTime(), PointDoubler()]

        self.locked_out = False
        self.final_wager = 0

    # Add money after a correct answer.
    def add_score(self, points):
        self.score += points

    # Lose money after a wrong answer.
    def lose_score(self, points):
        self.score -= points

    # Reset player data for a new game.
    def reset_score(self):
        self.score = 0
        self.powerups = [Strike(), ExtraTime(), PointDoubler()]
        self.locked_out = False
        self.final_wager = 0


# Human player.
class HumanPlayer(Player):
    def __init__(self, name):
        super().__init__(name)


# Fake AI player.
class AIPlayer(Player):
    def __init__(self, name):
        super().__init__(name)
        self.buzz_time = 0

    # Harder clues have lower AI accuracy.
    def get_ai_accuracy(self, points, round_num):
        # Round 2 doubles points, so I divide it back a bit.
        adjusted_points = points / round_num

        if adjusted_points <= 200:
            return 0.78
        if adjusted_points <= 400:
            return 0.66
        if adjusted_points <= 600:
            return 0.54
        if adjusted_points <= 800:
            return 0.42
        if adjusted_points <= 1000:
            return 0.30

        return 0.20

    # Give AI a fake buzzer delay.
    def set_buzz_time(self, current_time):
        self.buzz_time = current_time + random.randint(1000, 3000)