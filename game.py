# game.py
# Main game controller for the Jeopardy

import os
import pygame
import random
import math

from board import Board
from player import HumanPlayer, AIPlayer
from question import Question
from scoreboard import Scoreboard
from ui import Button, TextBox


# controls the whole flow
class Game:
    def __init__(self, screen, clock, settings):
        self.screen = screen
        self.clock = clock
        self.settings = settings

        self.width = settings["screen_width"]
        self.height = settings["screen_height"]
        self.fps = settings["fps"]
        self.running = True
        self.current_page = "menu"

        self.title_font = pygame.font.SysFont("arial", 54, bold=True)
        self.big_font = pygame.font.SysFont("arial", 36, bold=True)
        self.font = pygame.font.SysFont("arial", 26)
        self.small_font = pygame.font.SysFont("arial", 20)

        self.background_image = self.load_background_image()
        self.start_background_music()

        self.board = None
        self.selected_question = None
        self.option_buttons = []
        self.result_message = ""

        self.menu_buttons = []
        self.result_buttons = []
        self.game_over_buttons = []

        self.make_menu_buttons()
        self.make_result_buttons()
        self.make_game_over_buttons()

        self.players = [
            HumanPlayer("You"),
            AIPlayer("AI No.1"),
            AIPlayer("AI No.2")
        ]

        self.scoreboard = Scoreboard(self.players, self.font, self.small_font, self.width)

        self.current_round = 1  # round 1; round 2 double; round 3 final
        self.current_picker = self.players[0] # human to choose first 
        self.current_responder = None
        self.current_wager = 0

        self.buzz_time_limit = 6000
        self.answer_time_limit = 5000
        self.final_answer_time_limit = 15000

        self.phase_start_time = 0 
        self.final_category_start_time = 0
        self.ai_answer_time = 0
        self.ai_pick_start_time = 0

        self.wrong_pause_start_time = 0
        self.wrong_message = ""

        self.ai_dd_start_time = 0
        self.ai_dd_wager = 0
        self.ai_dd_reveal_start_time = 0
        self.dd_wrong_start_time = 0

        self.auto_reveal_start_time = 0
        self.highlight_correct = False
        self.wrong_selected_option = ""
        self.locked_reasons = {}

        self.attempt_button = Button(self.width // 2 - 100, 500, 200, 60, "Attempt!", self.font)
        self.dd_continue_btn = Button(self.width // 2 - 130, 500, 260, 65, "Continue", self.font)

        self.wager_textbox = TextBox(self.width // 2 - 100, 400, 200, 50, self.font)
        self.wager_yes_btn = Button(self.width // 2 - 110, 450, 100, 50, "Yes", self.font)
        self.wager_no_btn = Button(self.width // 2 + 10, 450, 100, 50, "No", self.font)
        self.wager_confirm_btn = Button(self.width // 2 - 100, 470, 200, 50, "Confirm Wager", self.font)

        self.powerup_buttons = []
        self.crossed_out_options = []
        self.used_question_texts = []
        self.final_auto_skip_time = 0

    # load the background image 
    def load_background_image(self):
        image_path = os.path.join(self.settings["image_dir"], "background.png")

        if not os.path.exists(image_path):
            return None

        try:
            image = pygame.image.load(image_path).convert()
            image = pygame.transform.scale(image, (self.width, self.height))
            return image
        except pygame.error:
            print("Background image failed to load.")
            return None

    def start_background_music(self):
        sound_dir = self.settings["sound_dir"]
        music_names = ["bgm.mp3", "bgm.wav", "bgm.ogg"]

        for music_name in music_names:
            music_path = os.path.join(sound_dir, music_name)

            if os.path.exists(music_path):
                try:
                    pygame.mixer.music.load(music_path)
                    pygame.mixer.music.set_volume(0.25)
                    pygame.mixer.music.play(-1)
                    return
                except pygame.error:
                    print("Background music failed to load.")
                    return

    # draw darken background
    def draw_background(self):
        if self.background_image is not None:
            self.screen.blit(self.background_image, (0, 0))

            shade = pygame.Surface((self.width, self.height))
            shade.set_alpha(95)
            shade.fill((0, 0, 30))
            self.screen.blit(shade, (0, 0))
        else:
            self.screen.fill((18, 20, 55))

    # main pygame loop
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(self.fps)

    # read event
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.handle_mouse_click(event.pos)
                    # wager time
                    if self.current_page in ["wager_input", "final_wager_input"]:
                        self.wager_textbox.handle_event(event)

            elif event.type == pygame.KEYDOWN:
                self.handle_key_press(event)

                if self.current_page in ["wager_input", "final_wager_input"]:
                    self.wager_textbox.handle_event(event)

    # when mouse clicks 
    def handle_mouse_click(self, pos):
        if self.current_page == "menu":
            self.handle_menu_click(pos)

        elif self.current_page == "board":
            if self.current_picker == self.players[0]:
                question = self.board.get_clicked_question(pos)

                if question is not None:
                    self.select_question(question)

        elif self.current_page == "buzzing":
            if self.attempt_button.is_clicked(pos) and not self.players[0].locked_out:
                self.current_responder = self.players[0]
                self.enter_answering()

        elif self.current_page == "answering":
            if self.current_responder == self.players[0]:
                for button in self.option_buttons:
                    if button.is_clicked(pos) and button.text not in self.crossed_out_options:
                        self.process_answer(button.text)
                        break

                for i, btn in enumerate(self.powerup_buttons):
                    if btn.is_clicked(pos) and not btn.disabled:
                        self.use_powerup(i)

        elif self.current_page == "wager_prompt":
            if self.wager_yes_btn.is_clicked(pos):
                self.wager_textbox.clear()
                self.wager_textbox.active = True
                self.current_page = "wager_input"

            elif self.wager_no_btn.is_clicked(pos):
                self.current_wager = 5
                self.enter_answering()

        elif self.current_page == "wager_input":
            if self.wager_confirm_btn.is_clicked(pos):
                self.validate_and_start_wager()

        elif self.current_page == "final_wager_prompt":
            if self.players[0].score < 1:
                pass
            else:
                if self.wager_yes_btn.is_clicked(pos):
                    self.wager_textbox.clear()
                    self.wager_textbox.active = True
                    self.current_page = "final_wager_input"

                elif self.wager_no_btn.is_clicked(pos):
                    self.current_wager = 0
                    self.start_final_answering()

        elif self.current_page == "final_wager_input":
            if self.wager_confirm_btn.is_clicked(pos):
                try:
                    wager = int(self.wager_textbox.get_text())

                    if 0 <= wager <= self.players[0].score:
                        self.current_wager = wager
                        self.start_final_answering()
                except ValueError:
                    pass

        elif self.current_page == "final_answering":
            for button in self.option_buttons:
                if button.is_clicked(pos):
                    self.process_final_answer(button.text)
                    break

        elif self.current_page == "dd_wrong_pause":
            if self.current_responder == self.players[0]:
                if self.dd_continue_btn.is_clicked(pos):
                    self.host_pick_next_question()

        elif self.current_page == "result":
            self.handle_result_click(pos)

        elif self.current_page == "game_over":
            self.handle_game_over_click(pos)

    # only two key: esc and r
    def handle_key_press(self, event):
        if event.key == pygame.K_ESCAPE:
            self.running = False

        if event.key == pygame.K_r and self.current_page == "game_over":
            self.start_new_game()

    # menu button
    def handle_menu_click(self, pos):
        if self.menu_buttons[0].is_clicked(pos):
            self.start_new_game()
        elif self.menu_buttons[1].is_clicked(pos):
            self.running = False

    # after the result 
    def handle_result_click(self, pos):
        if self.result_buttons[0].is_clicked(pos):
            if self.board.is_finished():
                if self.current_round == 1:
                    self.current_round = 2
                    self.start_round()
                else:
                    self.start_final_jeopardy()
            else:
                self.current_page = "board"

                if isinstance(self.current_picker, AIPlayer):
                    self.ai_pick_start_time = pygame.time.get_ticks()

    # game over buttons
    def handle_game_over_click(self, pos):
        if self.game_over_buttons[0].is_clicked(pos):
            self.start_new_game()
        elif self.game_over_buttons[1].is_clicked(pos):
            self.running = False

    # avoid text like "You is" and "You gets"
    def get_is_text(self, player, action_text):
        if player == self.players[0]:
            return "You are " + action_text

        return player.name + " is " + action_text
    def get_gets_text(self, player, action_text):
        if player == self.players[0]:
            return "You get " + action_text

        return player.name + " gets " + action_text

    # give AI players different buzz times to keep fair
    def reset_ai_buzz_times(self, start_time):
        ai_players = [p for p in self.players if isinstance(p, AIPlayer) and not p.locked_out]
        delays = random.sample(
            [random.randint(1500, 3500), random.randint(4000, 6000)],
            len(ai_players)
        )
        for i, p in enumerate(ai_players):
            p.buzz_time = start_time + delays[i]

    # select a clue
    def select_question(self, question):
        self.selected_question = question
        self.crossed_out_options = []
        self.highlight_correct = False
        self.wrong_selected_option = ""
        self.locked_reasons = {}

        self.make_option_buttons(question)
        self.update_powerup_buttons()
        self.ai_pick_start_time = 0

        for p in self.players:
            p.locked_out = False

        if question.is_daily_double:
            self.current_responder = self.current_picker

            if isinstance(self.current_picker, AIPlayer):
                self.current_page = "ai_daily_double_pause"
                self.ai_dd_start_time = pygame.time.get_ticks()
            else:
                self.current_page = "wager_prompt"
        else:
            self.current_page = "buzzing"
            self.phase_start_time = pygame.time.get_ticks()
            self.reset_ai_buzz_times(self.phase_start_time)

    # start the answering phase
    def enter_answering(self):
        self.current_page = "answering"
        self.phase_start_time = pygame.time.get_ticks()
        self.update_powerup_buttons()

        if isinstance(self.current_responder, AIPlayer):
            self.ai_answer_time = self.phase_start_time + random.randint(2000, 6000)

    # respond to the chosen answer
    def process_answer(self, answer_text, reason="wrong"):
        correct = self.selected_question.check_answer(answer_text)
        is_dd = self.selected_question.is_daily_double

        if is_dd:
            points = self.selected_question.get_actual_points(self.current_wager)
        else:
            points = self.selected_question.get_actual_points()

        if correct:
            self.current_responder.add_score(points)

            if self.current_responder == self.players[0]:
                self.result_message = f"You are correct! +${points}"
            else:
                self.result_message = f"{self.current_responder.name} is correct! +${points}"

            self.current_picker = self.current_responder
            self.board.mark_question_used(self.selected_question)
            self.current_page = "result"

        else:
            self.current_responder.lose_score(points)
            self.locked_reasons[self.current_responder] = reason
            self.current_responder.locked_out = True
            self.wrong_message = self.get_is_text(self.current_responder, f"wrong! -${points}")

            # mark the wrong option
            if reason == "wrong":
                self.wrong_selected_option = answer_text
                self.crossed_out_options.append(answer_text)
            else:
                self.wrong_selected_option = ""

            if is_dd:
                self.board.mark_question_used(self.selected_question)
                self.highlight_correct = True
                self.current_page = "dd_wrong_pause"
                self.dd_wrong_start_time = pygame.time.get_ticks()
            else:
                self.current_page = "wrong_answer_pause"
                self.wrong_pause_start_time = pygame.time.get_ticks()

    # score the human answer of final
    def process_final_answer(self, answer_text):
        correct = self.selected_question.check_answer(answer_text)

        if correct:
            self.players[0].add_score(self.current_wager)
        else:
            self.players[0].lose_score(self.current_wager)

        self.resolve_final_jeopardy()

    # use one power-up (only for human)
    def use_powerup(self, index):
        player = self.players[0]
        powerup = player.powerups[index]

        if powerup.name == "Strike":
            wrong_opts = [
                opt for opt in self.selected_question.options
                if opt != self.selected_question.answer and opt not in self.crossed_out_options
            ]

            if wrong_opts:
                removed = random.choice(wrong_opts)
                self.crossed_out_options.append(removed)
                powerup.use(self.selected_question)

        elif powerup.name == "Extra Time":
            powerup.use(self)

        elif powerup.name == "Point Doubler":
            powerup.use(self.selected_question)

        self.update_powerup_buttons()

    # refresh power-up buttons
    def update_powerup_buttons(self):
        self.powerup_buttons = []
        x, y = 20, self.height - 150

        for p in self.players[0].powerups:
            btn = Button(x, y, 160, 40, f"{p.name} ({p.count})", self.small_font)

            if p.count <= 0 or self.current_page not in ["answering", "buzzing"] or self.current_responder != self.players[0]:
                btn.set_disabled(True)

            self.powerup_buttons.append(btn)
            y += 50

    # check dd wager
    def validate_and_start_wager(self):
        try:
            wager = int(self.wager_textbox.get_text())

            min_wager = self.selected_question.points
            max_wager = self.current_responder.score

            if max_wager < min_wager:
                min_wager = max_wager

            if min_wager <= wager <= max_wager:
                self.current_wager = wager
                self.enter_answering()

        except ValueError:
            pass

    # update timers and AI player actions
    def update(self):
        now = pygame.time.get_ticks()

        if self.current_page == "board":
            if isinstance(self.current_picker, AIPlayer):
                if self.ai_pick_start_time == 0:
                    self.ai_pick_start_time = now

                if now - self.ai_pick_start_time >= 5000:
                    unused_questions = [q for rect, q in self.board.question_rects if not q.is_used()]

                    if unused_questions:
                        chosen_q = random.choice(unused_questions)
                        self.select_question(chosen_q)
                    else:
                        self.current_page = "result"

        elif self.current_page == "ai_daily_double_pause":
            if now - self.ai_dd_start_time >= 2000:
                min_wager = self.selected_question.points
                max_wager = self.current_responder.score

                if max_wager < min_wager:
                    min_wager = max_wager

                if max_wager <= 0:
                    self.ai_dd_wager = 0
                else:
                    self.ai_dd_wager = random.randint(min_wager, max_wager)

                self.current_page = "ai_daily_double_reveal"
                self.ai_dd_reveal_start_time = now

        elif self.current_page == "ai_daily_double_reveal":
            if now - self.ai_dd_reveal_start_time >= 2000:
                self.current_wager = self.ai_dd_wager
                self.enter_answering()

        elif self.current_page == "buzzing":
            elapsed = now - self.phase_start_time

            if elapsed > self.buzz_time_limit:
                self.result_message = "Time's up! No one buzzed in."
                self.highlight_correct = True
                self.board.mark_question_used(self.selected_question)
                self.current_page = "result"

            else:
                for p in self.players:
                    if isinstance(p, AIPlayer) and not p.locked_out and now >= p.buzz_time:
                        self.current_responder = p
                        self.enter_answering()
                        break

        elif self.current_page == "answering":
            elapsed = now - self.phase_start_time

            if elapsed > self.answer_time_limit:
                self.process_answer("TIME_OUT_WRONG", reason="timeout")

            elif isinstance(self.current_responder, AIPlayer) and now >= self.ai_answer_time:
                accuracy = self.current_responder.get_ai_accuracy(
                    self.selected_question.points, self.current_round
                )

                if random.random() < accuracy:
                    self.process_answer(self.selected_question.answer)
                else:
                    wrong_options = [opt for opt in self.selected_question.options if opt != self.selected_question.answer]

                    if wrong_options:
                        self.process_answer(random.choice(wrong_options))
                    else:
                        self.process_answer("AI_WRONG")

        elif self.current_page == "wrong_answer_pause":
            if now - self.wrong_pause_start_time >= 1500:
                available_players = [p for p in self.players if not p.locked_out]

                if len(available_players) == 0:
                    self.board.mark_question_used(self.selected_question)
                    self.result_message = "All players answered wrong. Question voided."
                    self.highlight_correct = True
                    self.current_page = "result"

                elif len(available_players) == 1:
                    has_timeout = any(self.locked_reasons.get(p) == "timeout" for p in self.players if p.locked_out)

                    if not has_timeout:
                        self.current_responder = available_players[0]
                        self.highlight_correct = True
                        self.current_page = "auto_correct_reveal"
                        self.auto_reveal_start_time = now
                    else:
                        self.current_page = "buzzing"
                        self.phase_start_time = now
                        self.current_responder = None
                        self.reset_ai_buzz_times(now)

                else:
                    self.current_page = "buzzing"
                    self.phase_start_time = now
                    self.current_responder = None
                    self.reset_ai_buzz_times(now)

        elif self.current_page == "dd_wrong_pause":
            if self.current_responder != self.players[0]:
                if now - self.dd_wrong_start_time >= 3000:
                    self.host_pick_next_question()

        elif self.current_page == "auto_correct_reveal":
            if now - self.auto_reveal_start_time >= 2000:
                points = self.selected_question.get_actual_points()

                self.current_responder.add_score(points)
                self.current_picker = self.current_responder
                self.board.mark_question_used(self.selected_question)

                if self.current_responder == self.players[0]:
                    self.result_message = f"You get +${points} because others were wrong."
                else:
                    self.result_message = f"{self.current_responder.name} gets +${points} because others were wrong."

                self.highlight_correct = False
                self.current_page = "result"

        elif self.current_page == "final_category_reveal":
            if now - self.final_category_start_time >= 3000:
                self.current_page = "final_wager_prompt"
                self.final_auto_skip_time = 0

        elif self.current_page == "final_wager_prompt":
            if self.players[0].score < 1:
                if self.final_auto_skip_time == 0:
                    self.final_auto_skip_time = now
                elif now - self.final_auto_skip_time >= 3000:
                    self.players[0].final_wager = 0
                    self.start_final_answering()

        elif self.current_page == "final_answering":
            elapsed = now - self.phase_start_time

            if elapsed > self.final_answer_time_limit:
                self.players[0].lose_score(self.current_wager)
                self.resolve_final_jeopardy()

    # when picker is host
    def host_pick_next_question(self):
        unused_questions = [q for rect, q in self.board.question_rects if not q.is_used()]

        if unused_questions:
            chosen_q = random.choice(unused_questions)
            self.select_question(chosen_q)
        else:
            self.current_page = "result"

    # reset everything for new game
    def start_new_game(self):
        self.used_question_texts = []

        for p in self.players:
            p.reset_score()

        self.current_round = 1
        self.current_picker = self.players[0]
        self.answer_time_limit = 5000
        self.ai_pick_start_time = 0

        questions = self.load_questions()
        self.board = Board(questions, self.width, self.height, self.font)
        self.board.init_daily_doubles(self.current_round)

        self.selected_question = None
        self.result_message = ""
        self.current_page = "board"

    # start round 1 or round double
    def start_round(self):
        questions = self.load_questions()
        self.answer_time_limit = 5000

        if self.current_round == 2:
            for q in questions:
                q.points *= 2

        self.board = Board(questions, self.width, self.height, self.font)
        self.board.init_daily_doubles(self.current_round)

        self.current_page = "board"
        self.current_picker = min(self.players, key=lambda p: p.score)

        if isinstance(self.current_picker, AIPlayer):
            self.ai_pick_start_time = pygame.time.get_ticks()

    # round final
    def start_final_jeopardy(self): # final category reveal
        questions = self.load_questions()

        if len(questions) > 0:
            self.selected_question = questions[0]
        else:
            self.selected_question = self.create_sample_questions()[0]

        self.crossed_out_options = []
        self.make_option_buttons(self.selected_question)
        self.wager_textbox.clear()

        self.current_page = "final_category_reveal"
        self.final_category_start_time = pygame.time.get_ticks()
        self.final_auto_skip_time = 0

    def start_final_answering(self): # final answering
        self.setup_final_answers()
        self.current_page = "final_answering"
        self.phase_start_time = pygame.time.get_ticks()

    def setup_final_answers(self): # AIplayer choose final wager
        for p in self.players:
            if isinstance(p, AIPlayer):
                if p.score < 1:
                    p.final_wager = 0
                else:
                    max_wager = p.score
                    u = random.random()
                    p.final_wager = int(max_wager - max_wager * math.sqrt(1 - u))

    def resolve_final_jeopardy(self): # the round finish
        for p in self.players:
            if isinstance(p, AIPlayer):
                if p.score < 1:
                    continue

                accuracy = 0.5

                if random.random() < accuracy:
                    p.add_score(p.final_wager)
                else:
                    p.lose_score(p.final_wager)

        self.current_page = "game_over"

    # use AI questions, instead samples
    def load_questions(self):
        if self.settings["use_ai_questions"]:
            questions = self.load_ai_questions()

            if len(questions) > 0:
                return questions

        return self.create_sample_questions()

    # load questions from the AI 
    def load_ai_questions(self):
        try:
            from ai_generator import AIQuestionGenerator

            generator = AIQuestionGenerator(self.settings["api_key"], self.used_question_texts)
            questions = generator.generate_questions()

            if questions:
                for question in questions:
                    text = question.category + " | " + question.clue + " | " + question.answer
                    self.used_question_texts.append(text)

                return questions

            return []

        except Exception as error:
            print("AI question loading failed:", error)
            return []

    # draw the page
    def draw(self):
        self.draw_background()

        if self.current_page == "menu":
            self.draw_menu()

        elif self.current_page == "board":
            self.scoreboard.draw(self.screen)
            self.board.draw(self.screen)

            if isinstance(self.current_picker, AIPlayer):
                self.draw_center_text(f"{self.current_picker.name} is picking...", self.font, 72, (255, 255, 0))
            else:
                self.draw_picker_indicator()

        elif self.current_page == "buzzing":
            self.scoreboard.draw(self.screen)
            self.draw_question_text()
            self.draw_timer(self.buzz_time_limit)

            if not self.players[0].locked_out:
                self.attempt_button.draw(self.screen)

        elif self.current_page == "answering":
            self.scoreboard.draw(self.screen)
            self.draw_question_text()
            self.draw_timer(self.answer_time_limit)
            self.draw_option_buttons()
            self.draw_responder_info()

        elif self.current_page == "wrong_answer_pause":
            self.scoreboard.draw(self.screen)
            self.draw_question_text()
            self.draw_option_buttons()
            self.draw_center_text(self.wrong_message, self.big_font, 640, (255, 80, 80))

        elif self.current_page == "dd_wrong_pause":
            self.scoreboard.draw(self.screen)
            self.draw_question_text()
            self.draw_option_buttons()
            self.draw_center_text(self.wrong_message, self.big_font, 640, (255, 80, 80))
            self.draw_center_text("Picker: Host", self.font, 72, (255, 220, 80))

            if self.current_responder == self.players[0]:
                self.dd_continue_btn.draw(self.screen)

        elif self.current_page == "auto_correct_reveal":
            self.scoreboard.draw(self.screen)
            self.draw_question_text()
            self.draw_option_buttons()

            text = self.get_gets_text(self.current_responder, "the points!")
            self.draw_center_text(text, self.big_font, 640, (80, 255, 80))

        elif self.current_page == "ai_daily_double_pause":
            self.scoreboard.draw(self.screen)
            self.draw_center_text("DAILY DOUBLE!", self.title_font, 100, (255, 100, 100))
            self.draw_center_text(f"{self.current_responder.name} is thinking...", self.big_font, 250, (255, 255, 255))

        elif self.current_page == "ai_daily_double_reveal":
            self.scoreboard.draw(self.screen)
            self.draw_center_text("DAILY DOUBLE!", self.title_font, 100, (255, 100, 100))
            self.draw_center_text(f"{self.current_responder.name} wagers: ${self.ai_dd_wager}", self.big_font, 250, (255, 220, 80))

        elif self.current_page == "wager_prompt" or self.current_page == "final_wager_prompt":
            self.scoreboard.draw(self.screen)

            title = "DAILY DOUBLE!" if self.current_page == "wager_prompt" else "FINAL JEOPARDY!"
            self.draw_center_text(title, self.title_font, 100, (255, 100, 100))

            if self.current_page == "final_wager_prompt" and self.players[0].score < 1:
                self.draw_center_text("You have less than $1 and cannot participate.", self.big_font, 380, (255, 80, 80))
                self.draw_center_text("Skipping...", self.font, 430, (200, 200, 200))
            else:
                self.draw_center_text("Wager option:", self.big_font, 380, (255, 255, 255))
                self.wager_yes_btn.draw(self.screen)
                self.wager_no_btn.draw(self.screen)

        elif self.current_page == "wager_input" or self.current_page == "final_wager_input":
            self.scoreboard.draw(self.screen)

            if self.current_page == "wager_input":
                min_wager = self.selected_question.points
                max_wager = self.current_responder.score

                if max_wager < min_wager:
                    min_wager = max_wager

                text = f"Enter Wager ({min_wager} - {max_wager}):"
            else:
                max_wager = max(0, self.players[0].score)
                text = f"Enter Wager (0 - {max_wager}):"

            self.draw_center_text(text, self.big_font, 350, (255, 255, 255))
            self.wager_textbox.draw(self.screen)
            self.wager_confirm_btn.draw(self.screen)

        elif self.current_page == "final_category_reveal":
            self.draw_final_wagers()
            self.draw_center_text("FINAL JEOPARDY!", self.title_font, 120, (255, 100, 100))
            self.draw_center_text("Category:", self.big_font, 250, (255, 255, 255))
            self.draw_center_text(self.selected_question.category, self.big_font, 310, (255, 220, 80))

        elif self.current_page == "final_answering":
            self.draw_final_wagers()
            self.draw_question_text()
            self.draw_timer(self.final_answer_time_limit)
            self.draw_option_buttons()

        elif self.current_page == "result":
            self.draw_result()

        elif self.current_page == "game_over":
            self.draw_game_over()

        if self.current_page in ["buzzing", "answering", "wrong_answer_pause", "dd_wrong_pause", "auto_correct_reveal"]:
            for btn in self.powerup_buttons:
                btn.draw(self.screen)

        pygame.display.flip()

    # draw final wager boxes below
    def draw_final_wagers(self):
        box_width = 250
        box_height = 70
        total_width = 3 * box_width + 2 * 10
        start_x = self.width // 2 - total_width // 2
        y = 10

        for i, p in enumerate(self.players):
            x = start_x + i * (box_width + 10)
            rect = pygame.Rect(x, y, box_width, box_height)

            is_eligible = p.score >= 1
            color = (12, 25, 75) if is_eligible else (30, 30, 30)

            pygame.draw.rect(self.screen, color, rect, border_radius=8)
            pygame.draw.rect(self.screen, (255, 220, 80) if is_eligible else (100, 100, 100), rect, 2, border_radius=8)

            name_surf = self.font.render(p.name, True, (255, 255, 255) if is_eligible else (100, 100, 100))
            name_rect = name_surf.get_rect(centerx=rect.centerx, y=rect.y + 8)
            self.screen.blit(name_surf, name_rect)

            wager_val = getattr(p, "final_wager", 0)

            if not is_eligible:
                wager_text = "OUT"
            else:
                wager_text = f"${wager_val}"

            wager_surf = self.big_font.render(wager_text, True, (255, 220, 80) if is_eligible else (100, 100, 100))
            wager_rect = wager_surf.get_rect(centerx=rect.centerx, y=rect.y + 35)
            self.screen.blit(wager_surf, wager_rect)

    # eraw timer
    def draw_timer(self, limit):
        elapsed = pygame.time.get_ticks() - self.phase_start_time
        time_left = max(0, limit - elapsed)
        ratio = time_left / limit

        bar_width = 400
        bar_height = 20
        x = self.width // 2 - bar_width // 2
        y = 320

        pygame.draw.rect(self.screen, (50, 50, 50), (x, y, bar_width, bar_height))

        if ratio > 0.5:
            color = (0, 255, 0)
        elif ratio > 0.2:
            color = (255, 255, 0)
        else:
            color = (255, 0, 0)

        pygame.draw.rect(self.screen, color, (x, y, int(bar_width * ratio), bar_height))

        time_text = self.small_font.render(f"{time_left / 1000:.1f}s", True, (255, 255, 255))
        self.screen.blit(time_text, (x + bar_width + 10, y))

    # draw answer options
    def draw_option_buttons(self):
        for button in self.option_buttons:
            if button.text == self.wrong_selected_option:
                pygame.draw.rect(self.screen, (130, 30, 30), button.rect, border_radius=10)
                pygame.draw.rect(self.screen, (255, 50, 50), button.rect, 2, border_radius=10)

                text_surface = self.font.render(button.text, True, (255, 255, 255))
                text_rect = text_surface.get_rect(center=button.rect.center)
                self.screen.blit(text_surface, text_rect)

            elif button.text in self.crossed_out_options:
                pygame.draw.rect(self.screen, (100, 30, 30), button.rect, border_radius=10)
                pygame.draw.rect(self.screen, (200, 50, 50), button.rect, 2, border_radius=10)

                text_surface = self.font.render(button.text, True, (150, 150, 150))
                text_rect = text_surface.get_rect(center=button.rect.center)
                self.screen.blit(text_surface, text_rect)

                pygame.draw.line(
                    self.screen, (255, 0, 0),
                    (button.rect.left + 10, button.rect.centery),
                    (button.rect.right - 10, button.rect.centery), 3
                )

            elif self.highlight_correct and button.text == self.selected_question.answer:
                pygame.draw.rect(self.screen, (30, 130, 30), button.rect, border_radius=10)
                pygame.draw.rect(self.screen, (80, 255, 80), button.rect, 2, border_radius=10)

                text_surface = self.font.render(button.text, True, (255, 255, 255))
                text_rect = text_surface.get_rect(center=button.rect.center)
                self.screen.blit(text_surface, text_rect)

            else:
                button.draw(self.screen)

    # showing answering player
    def draw_responder_info(self):
        if self.current_responder:
            text = self.get_is_text(self.current_responder, "answering...")
            surf = self.small_font.render(text, True, (255, 255, 0))
            self.screen.blit(surf, (self.width // 2 - surf.get_width() // 2, 285))

    # showing player picking next clue
    def draw_picker_indicator(self):
        text = f"Picker: {self.current_picker.name} (Select a question)"
        surf = self.font.render(text, True, (255, 220, 80))
        self.screen.blit(surf, (self.width // 2 - surf.get_width() // 2, 72))

    # draw the clue 
    def draw_question_text(self):
        question = self.selected_question
        title = question.category + " - $" + str(question.points)

        self.draw_center_text(title, self.big_font, 120, (255, 220, 80))

        lines = self.wrap_text(question.clue, self.font, 850)
        y = 190

        for line in lines:
            self.draw_center_text(line, self.font, y, (255, 255, 255))
            y += 34

    # draw menu
    def draw_menu(self):
        self.draw_center_text("JEOPARDY!", self.title_font, 170, (255, 220, 80))

        for button in self.menu_buttons:
            button.draw(self.screen)

    # draw result 
    def draw_result(self):
        self.scoreboard.draw(self.screen)
        self.draw_center_text(self.result_message, self.big_font, 240, (255, 255, 255))

        if self.highlight_correct:
            self.draw_option_buttons()

        y_pos = 500

        if self.board.is_finished():
            sorted_players = sorted(self.players, key=lambda p: p.score, reverse=True)
            self.draw_center_text("Round Complete!", self.big_font, y_pos, (255, 220, 80))
            y_pos += 45

            for i, p in enumerate(sorted_players):
                color = (255, 255, 0) if i == 0 else (200, 200, 200)
                rank_text = f"{i + 1}. {p.name}: ${p.score}"
                self.draw_center_text(rank_text, self.font, y_pos, color)
                y_pos += 35

            self.result_buttons[0].rect.y = y_pos + 20
            self.result_buttons[0].text = "Next Round"

        else:
            text = "Go back to the board."
            self.draw_center_text(text, self.font, y_pos, (220, 220, 220))
            self.result_buttons[0].rect.y = y_pos + 40
            self.result_buttons[0].text = "Continue"

        for button in self.result_buttons:
            button.draw(self.screen)

    # draw final ranking
    def draw_game_over(self):
        self.draw_center_text("Game Over", self.title_font, 150, (255, 220, 80))

        y_pos = 230
        sorted_players = sorted(self.players, key=lambda p: p.score, reverse=True)

        for i, p in enumerate(sorted_players):
            color = (255, 255, 0) if i == 0 else (255, 255, 255)
            score_text = f"{p.name}: ${p.score}"

            self.draw_center_text(score_text, self.big_font, y_pos, color)
            y_pos += 50

        for button in self.game_over_buttons:
            button.draw(self.screen)

    # create menu button
    def make_menu_buttons(self):
        x = self.width // 2 - 130

        self.menu_buttons = [
            Button(x, 340, 260, 65, "Start Game", self.font),
            Button(x, 430, 260, 65, "Quit", self.font)
        ]

    # create result button
    def make_result_buttons(self):
        self.result_buttons = [
            Button(self.width // 2 - 130, 380, 260, 65, "Continue", self.font)
        ]

    # create game over buttons
    def make_game_over_buttons(self):
        x = self.width // 2 - 130

        self.game_over_buttons = [
            Button(x, 420, 260, 65, "Restart", self.font),
            Button(x, 510, 260, 65, "Quit", self.font)
        ]

    # create answer option buttons
    def make_option_buttons(self, question):
        self.option_buttons = []

        button_width = 620
        button_height = 58
        x = self.width // 2 - button_width // 2
        y = 400

        for option in question.options:
            self.option_buttons.append(Button(x, y, button_width, button_height, option, self.font))
            y += 78

    # draw text centered
    def draw_center_text(self, text, font, y, color):
        surface = font.render(text, True, color)
        rect = surface.get_rect(centerx=self.width // 2, y=y)
        self.screen.blit(surface, rect)

    # split long clue 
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

    # samples
    def create_sample_questions(self):
        questions = []

        questions.append(Question("Science", "This force pulls objects toward the Earth.", "Gravity", 200, ["Gravity", "Friction", "Magnetism"]))
        questions.append(Question("Science", "This part of the cell contains DNA.", "Nucleus", 400, ["Nucleus", "Ribosome", "Cell wall"]))
        questions.append(Question("Science", "This gas makes up most of Earth's atmosphere.", "Nitrogen", 600, ["Nitrogen", "Oxygen", "Carbon dioxide"]))
        questions.append(Question("Science", "This scale is used to measure earthquake size.", "Richter scale", 800, ["Richter scale", "Beaufort scale", "pH scale"]))
        questions.append(Question("Science", "This scientist developed the theory of general relativity.", "Albert Einstein", 1000, ["Albert Einstein", "Isaac Newton", "Galileo Galilei"]))

        questions.append(Question("History", "This ancient civilization built pyramids near the Nile.", "Egyptians", 200, ["Egyptians", "Romans", "Vikings"]))
        questions.append(Question("History", "This war ended in 1945.", "World War II", 400, ["World War II", "World War I", "Cold War"]))
        questions.append(Question("History", "This explorer is linked with the 1492 voyage to the Americas.", "Christopher Columbus", 600, ["Christopher Columbus", "Marco Polo", "James Cook"]))
        questions.append(Question("History", "This wall divided a European city during the Cold War.", "Berlin Wall", 800, ["Berlin Wall", "Great Wall", "Hadrian's Wall"]))
        questions.append(Question("History", "This revolution began in France in 1789.", "French Revolution", 1000, ["French Revolution", "Industrial Revolution", "Russian Revolution"]))

        questions.append(Question("Movies", "This movie features a cowboy doll named Woody.", "Toy Story", 200, ["Toy Story", "Cars", "Shrek"]))
        questions.append(Question("Movies", "This movie series has a school called Hogwarts.", "Harry Potter", 400, ["Harry Potter", "The Hobbit", "Star Wars"]))
        questions.append(Question("Movies", "This director made Jurassic Park and E.T.", "Steven Spielberg", 600, ["Steven Spielberg", "James Cameron", "Christopher Nolan"]))
        questions.append(Question("Movies", "This film has the quote 'May the Force be with you.'", "Star Wars", 800, ["Star Wars", "Avatar", "The Matrix"]))
        questions.append(Question("Movies", "This 2019 film won Best Picture and is from South Korea.", "Parasite", 1000, ["Parasite", "Minari", "Train to Busan"]))

        questions.append(Question("Sports", "This sport uses a racket and a shuttlecock.", "Badminton", 200, ["Badminton", "Tennis", "Squash"]))
        questions.append(Question("Sports", "This sport has a goalkeeper and a penalty kick.", "Football", 400, ["Football", "Baseball", "Volleyball"]))
        questions.append(Question("Sports", "This event is held every four years with summer and winter versions.", "Olympics", 600, ["Olympics", "World Cup", "Wimbledon"]))
        questions.append(Question("Sports", "This country is famous for sumo wrestling.", "Japan", 800, ["Japan", "Korea", "Thailand"]))
        questions.append(Question("Sports", "This tennis tournament is played on grass in London.", "Wimbledon", 1000, ["Wimbledon", "US Open", "French Open"]))

        questions.append(Question("Python", "This keyword defines a function.", "def", 200, ["def", "class", "while"]))
        questions.append(Question("Python", "This data type stores key-value pairs.", "dictionary", 400, ["dictionary", "list", "tuple"]))
        questions.append(Question("Python", "This built-in function gives the length of a list.", "len", 600, ["len", "range", "print"]))
        questions.append(Question("Python", "This keyword starts exception handling.", "try", 800, ["try", "with", "import"]))
        questions.append(Question("Python", "This method adds an item to the end of a list.", "append", 1000, ["append", "split", "strip"]))

        questions.append(Question("Geography", "This is the largest ocean on Earth.", "Pacific Ocean", 200, ["Pacific Ocean", "Atlantic Ocean", "Indian Ocean"]))
        questions.append(Question("Geography", "This country has cities named Toronto and Vancouver.", "Canada", 400, ["Canada", "Australia", "Ireland"]))
        questions.append(Question("Geography", "This desert is located in northern Africa.", "Sahara Desert", 600, ["Sahara Desert", "Gobi Desert", "Kalahari Desert"]))
        questions.append(Question("Geography", "This mountain range includes Mount Everest.", "Himalayas", 800, ["Himalayas", "Andes", "Alps"]))
        questions.append(Question("Geography", "This imaginary line divides Earth into Northern and Southern Hemispheres.", "Equator", 1000, ["Equator", "Prime Meridian", "Tropic of Cancer"]))

        return questions