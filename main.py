# main.py
# Entry point of the Jeopardy game

import os
import pygame

from game import Game


# I put these here because main.py is easy to find when testing.
SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 700
FPS = 60

GAME_TITLE = "AIST1110 Jeopardy"

# For early testing, False is safer.
# We can turn it on after the board works without API.
USE_AI_QUESTIONS = True

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE_DIR, "images")
SOUND_DIR = os.path.join(BASE_DIR, "sounds")
DATA_DIR = os.path.join(BASE_DIR, "data")


# Load API key from local file.
def load_api_key():
    """
    Load API key from a local text file.
    The real key should not be written directly in code.
    """
    key_path = os.path.join(BASE_DIR, "api_key.txt")

    if not os.path.exists(key_path):
        # This is fine for testing with fake questions first.
        return ""

    with open(key_path, "r", encoding="utf-8") as file:
        api_key = file.read().strip()

    return api_key


# Keep game settings in one place.
def build_game_settings():
    """
    Keep settings in one dictionary so Game does not need many parameters.
    """
    settings = {
        "screen_width": SCREEN_WIDTH,
        "screen_height": SCREEN_HEIGHT,
        "fps": FPS,
        "title": GAME_TITLE,
        "use_ai_questions": USE_AI_QUESTIONS,
        "api_key": load_api_key(),
        "image_dir": IMAGE_DIR,
        "sound_dir": SOUND_DIR,
        "data_dir": DATA_DIR,
    }

    return settings


# Start pygame and run the game.
def main():
    """
    Start pygame and run the game.
    """
    pygame.init()
    pygame.font.init()

    settings = build_game_settings()

    screen = pygame.display.set_mode(
        (settings["screen_width"], settings["screen_height"])
    )
    pygame.display.set_caption(settings["title"])

    clock = pygame.time.Clock()

    # Game will control the main loop after this point.
    game = Game(screen, clock, settings)
    game.run()

    pygame.quit()


if __name__ == "__main__":
    main()