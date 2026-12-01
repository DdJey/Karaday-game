# scoreboard.py
# Draw player scores at the top

import pygame


# Small score bar for all players.
class Scoreboard:
    def __init__(self, players, font, small_font, screen_width):
        self.players = players
        self.font = font
        self.small_font = small_font
        self.screen_width = screen_width
        self.y = 10
        self.height = 60
        self.bg_color = (12, 25, 75)

    # Draw one score box for each player.
    def draw(self, screen):
        box_width = self.screen_width // len(self.players)

        for i, player in enumerate(self.players):
            rect = pygame.Rect(i * box_width + 10, self.y, box_width - 20, self.height)
            pygame.draw.rect(screen, self.bg_color, rect, border_radius=8)
            pygame.draw.rect(screen, (255, 220, 80), rect, 2, border_radius=8)

            score_text = f"{player.name}: ${player.score}"
            score_surf = self.font.render(score_text, True, (255, 255, 255))
            screen.blit(score_surf, (rect.x + 15, rect.y + 15))