import pygame

class Button:
    def __init__ (self, rect, color, text='', text_color=(0,0,0), font_size=30):
        self.rect = pygame.Rect(rect)
        self.color = color
        self.text = text
        self.text_color = text_color
        self.font_size = font_size
        self.font = pygame.font.Font(None, self.font_size)
    

class TextBox:
    def __init__ (self, rect, text='', text_color=(0,0,0), font_size=30):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.text_color = text_color
        self.font_size = font_size
        self.font = pygame.font.Font(None, self.font_size)

    def drawPos(self, surface, x, y):
        safe_text = "" if self.text is None else str(self.text)
        text_surf = self.font.render(safe_text, True, self.text_color)
        surface.blit(text_surf, (x, y))

    def drawCenter(self, surface, y):
        safe_text = "" if self.text is None else str(self.text)
        text_surf = self.font.render(safe_text, True, self.text_color)
        textpos = text_surf.get_rect(center=(self.rect.width//2, y))
        surface.blit(text_surf, textpos)


class TitreJeu (TextBox):
    def __init__ (self, rect):
        super().__init__(rect, text='Pokémon !', text_color=(0,0,0), font_size=56)

    def draw(self, surface):
        text_surf = self.font.render(self.text, True, self.text_color)
        textpos = text_surf.get_rect(center=(self.rect.width//2, 80))
        surface.blit(text_surf, textpos)