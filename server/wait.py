
import pygame
import sys

pygame.init()

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

WHITE = (255, 255, 255)
RED = (255, 0, 0)

font = pygame.font.SysFont(None, 120)
font_sattel = pygame.font.SysFont(None, 80)

text_original = font.render("Йде технічна робота!!!", True, RED)
text_rect_original = text_original.get_rect(center=screen.get_rect().center)

new_lines = ["", "Каса тимчасово не працює", "Не перезавантажуйте пристрій"]

text_new_lines = [font_sattel.render(line, True, RED) for line in new_lines]

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    screen.fill(WHITE)

    total_text_height = text_original.get_height() + sum(text.get_height() for text in text_new_lines)

    total_rect_height = 0
    screen_center = screen.get_rect().center
    screen_center = (screen_center[0], screen_center[1] - total_text_height // 2)
      
    screen.blit(text_original, (screen_center[0] - text_original.get_width() // 2, screen_center[1] + total_rect_height))
    total_rect_height += text_original.get_height()

    for text_surface in text_new_lines:
        screen.blit(text_surface, (screen_center[0] - text_surface.get_width() // 2, screen_center[1] + total_rect_height))
        total_rect_height += text_surface.get_height()

    pygame.display.flip()
                