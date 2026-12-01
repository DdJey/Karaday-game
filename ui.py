# ui.py
# Small UI classes for buttons and simple text drawing

import pygame


# Basic clickable button.
class Button:
    def __init__(self, x, y, width, height, text, font):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.normal_color = (35, 67, 160)
        self.hover_color = (52, 92, 200)
        self.border_color = (255, 220, 80)
        self.text_color = (255, 255, 255)
        self.disabled = False

    # Draw hover and disabled states.
    def draw(self, screen):
        mouse_pos = pygame.mouse.get_pos()

        if self.disabled:
            color = (55, 55, 70)
            text_color = (130, 130, 140)
        elif self.rect.collidepoint(mouse_pos):
            color = self.hover_color
            text_color = self.text_color
        else:
            color = self.normal_color
            text_color = self.text_color

        pygame.draw.rect(screen, color, self.rect, border_radius=10)
        pygame.draw.rect(screen, self.border_color, self.rect, 2, border_radius=10)

        text_surface = self.font.render(self.text, True, text_color)

        if text_surface.get_width() > self.rect.width - 20:
            # Simple fix for long answer options.
            small_font = pygame.font.SysFont("arial", 20)
            text_surface = small_font.render(self.text, True, text_color)

        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    # Check if mouse click hits this button.
    def is_clicked(self, pos):
        if self.disabled:
            return False

        return self.rect.collidepoint(pos)

    # Turn button on or off.
    def set_disabled(self, disabled):
        self.disabled = disabled


# Text box mainly used for wager input.
class TextBox:
    def __init__(self, x, y, width, height, font):
        self.rect = pygame.Rect(x, y, width, height)
        self.font = font
        self.text = ""
        self.active = False
        self.color = (255, 255, 255)
        self.active_color = (255, 220, 80)
        self.text_color = (20, 20, 20)

    # Only allow digit typing for wagers.
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)

        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key == pygame.K_RETURN:
                return self.text
            else:
                if len(self.text) < 10 and event.unicode.isdigit():
                    self.text += event.unicode

        return None

    # Draw the input box.
    def draw(self, screen):
        border_color = self.active_color if self.active else (180, 180, 180)

        pygame.draw.rect(screen, self.color, self.rect, border_radius=8)
        pygame.draw.rect(screen, border_color, self.rect, 2, border_radius=8)

        text_surface = self.font.render(self.text, True, self.text_color)

        text_rect = text_surface.get_rect()
        text_rect.x = self.rect.x + 12
        text_rect.centery = self.rect.centery

        screen.blit(text_surface, text_rect)

    # Clear old wager text.
    def clear(self):
        self.text = ""

    # Return current typed text.
    def get_text(self):
        return self.text