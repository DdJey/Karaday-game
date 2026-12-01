# board.py
# Draw and control the Jeopardy question board

import pygame
import random


class Board:
    def __init__(self, questions, screen_width, screen_height, font):
        self.questions = questions
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.font = font

        self.categories = []
        self.question_groups = {}
        self.question_rects = []

        self.board_x = 40
        self.board_y = 105
        self.board_width = self.screen_width - 80
        self.header_height = 58
        self.cell_height = 72
        self.gap = 6  # the gap between

        self.cell_width = 0
        self.row_count = 0

        self.make_question_groups()  # group questions by category
        self.make_layout()

    def make_question_groups(self):
        self.categories = []
        self.question_groups = {}

        for question in self.questions:
            if question.category not in self.question_groups:
                self.question_groups[question.category] = []
                self.categories.append(question.category)

            self.question_groups[question.category].append(question)

        self.categories = self.categories[:6]

        for category in self.categories:
            self.question_groups[category].sort(key=self.get_question_points)
    
    def get_question_points(self, question):
        return question.points

    # pick daily doubles randomly
    def init_daily_doubles(self, round_num):
        all_questions = [q for rect, q in self.question_rects]

        if not all_questions:
            return

        # round 1 one, round 2 two
        if round_num == 1:
            count = 1
        else:
            count = 2

        daily_doubles = random.sample(all_questions, min(count, len(all_questions)))

        for q in daily_doubles:
            q.is_daily_double = True

    # create rect space of question 
    def make_layout(self):
        self.question_rects = []

        if len(self.categories) == 0:
            return

        column_count = len(self.categories)
        self.cell_width = (
            self.board_width - self.gap * (column_count - 1)
        ) // column_count

        self.row_count = 0

        for category in self.categories:
            if len(self.question_groups[category]) > self.row_count:
                self.row_count = len(self.question_groups[category])

        for col in range(column_count):
            category = self.categories[col]
            questions = self.question_groups[category][:5]

            for row in range(len(questions)):
                x = self.board_x + col * (self.cell_width + self.gap)
                y = self.board_y + self.header_height + self.gap
                y += row * (self.cell_height + self.gap)

                rect = pygame.Rect(x, y, self.cell_width, self.cell_height)
                self.question_rects.append((rect, questions[row]))

    def update(self):
        # Nothing moves now, but I keep this for the same game structure
        pass

    # draw board headers, questions
    def draw(self, screen):
        if len(self.categories) == 0:
            self.draw_center_text(screen, "No questions loaded", self.font, 330, (255, 255, 255))
            return

        self.draw_headers(screen)
        self.draw_question_cells(screen)

    # draw category 
    def draw_headers(self, screen):
        for col in range(len(self.categories)):
            category = self.categories[col]

            x = self.board_x + col * (self.cell_width + self.gap)
            y = self.board_y

            rect = pygame.Rect(x, y, self.cell_width, self.header_height)

            pygame.draw.rect(screen, (35, 67, 160), rect, border_radius=8)
            pygame.draw.rect(screen, (255, 220, 80), rect, 2, border_radius=8)

            lines = self.wrap_text(category, self.font, self.cell_width - 12)
            text_y = y + 8

            for line in lines[:2]:
                self.draw_text_in_rect(screen, line, self.font, rect, text_y, (255, 255, 255))
                text_y += 23

    # draw clue point 
    def draw_question_cells(self, screen):
        for rect, question in self.question_rects:
            if question.is_used():
                color = (35, 35, 70)
                text_color = (90, 90, 110)
                text = "USED"
            else:
                color = (20, 45, 140)
                text_color = (255, 220, 80)
                text = "$" + str(question.points)

            pygame.draw.rect(screen, color, rect, border_radius=8)
            pygame.draw.rect(screen, (240, 240, 240), rect, 2, border_radius=8)

            text_surface = self.font.render(text, True, text_color)
            text_rect = text_surface.get_rect(center=rect.center)

            screen.blit(text_surface, text_rect)

    # return the clicked
    def get_clicked_question(self, pos):
        for rect, question in self.question_rects:
            if rect.collidepoint(pos) and not question.is_used():
                return question

        return None

    # mark the used
    def mark_question_used(self, question):
        if question is not None:
            question.mark_used()

    # check if the round is done
    def is_finished(self):
        if len(self.question_rects) == 0:
            return True

        for rect, question in self.question_rects:
            if not question.is_used():
                return False

        return True

    # draw small text in a box
    def draw_text_in_rect(self, screen, text, font, rect, y, color):
        text_surface = font.render(text, True, color)

        text_rect = text_surface.get_rect()
        text_rect.centerx = rect.centerx
        text_rect.y = y

        screen.blit(text_surface, text_rect)

    # draw centered message
    def draw_center_text(self, screen, text, font, y, color):
        text_surface = font.render(text, True, color)

        text_rect = text_surface.get_rect()
        text_rect.centerx = self.screen_width // 2
        text_rect.y = y

        screen.blit(text_surface, text_rect)

    # split long text into shorter lines to output
    def wrap_text(self, text, font, max_width):
        words = text.split(" ")
        lines = []
        current_line = ""

        for word in words:
            test_line = current_line + word + " "

            if font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line != "":
                    lines.append(current_line.strip())

                current_line = word + " "

        if current_line != "":
            lines.append(current_line.strip())

        return lines