import os
import sys
import random
import math
import pygame
from collections import deque

# ---------- Config ----------
CELL_SIZE = 20
GRID_SIZE = 30
WIDTH = HEIGHT = CELL_SIZE * GRID_SIZE

# Colors
BG_COLOR = (0, 0, 0)          # deep space
SNAKE_COLOR = (0, 200, 0)     # green snake
APPLE_COLOR = (200, 0, 0)     # red apple

FPS = 12

# High score file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HIGHSCORE_FILE = os.path.join(BASE_DIR, "highscore.txt")

# Directions
DIRECTIONS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}


# ---------- Starfield (space background) ----------
def make_stars(count, size, speed_range):
    """Create stars with random positions, size (1..3), speed, and twinkle phase."""
    stars = []
    for _ in range(count):
        stars.append({
            "x": random.uniform(0, WIDTH),
            "y": random.uniform(0, HEIGHT),
            "size": size,
            "speed": random.uniform(*speed_range),
            "phase": random.uniform(0, math.tau)  # for twinkle
        })
    return stars


def draw_starfield(surface, layers, t, offset):
    """Animate parallax drift + soft twinkle."""
    for stars in layers:
        for s in stars:
            # parallax horizontal drift
            x = (s["x"] + offset * s["speed"]) % WIDTH
            y = s["y"]

            # twinkle brightness (180..255)
            b = 180 + int(75 * (0.5 + 0.5 * math.sin(0.9 * t + s["phase"])))
            color = (b, b, b)

            # tiny square is enough (fast)
            rect = pygame.Rect(int(x), int(y), s["size"], s["size"])
            surface.fill(color, rect)


# ---------- Utility: High score ----------
def load_high_score() -> int:
    try:
        with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip() or "0")
    except Exception:
        return 0


def save_high_score(score: int) -> None:
    try:
        with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            f.write(str(score))
    except Exception:
        pass


# ---------- Apple spawn ----------
def spawn_apple(snake: deque):
    if len(snake) >= GRID_SIZE * GRID_SIZE:
        return None
    snake_set = set(snake)
    while True:
        x = random.randint(0, GRID_SIZE - 1)
        y = random.randint(0, GRID_SIZE - 1)
        if (x, y) not in snake_set:
            return (x, y)


# ---------- Drawing helpers ----------
def draw_cell(surface, x, y, color):
    rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE - 1, CELL_SIZE - 1)
    pygame.draw.rect(surface, color, rect)


def draw_text(surface, text, pos, font, color=(220, 220, 220)):
    img = font.render(text, True, color)
    surface.blit(img, pos)


# ---------- Game ----------
def main():
    pygame.init()
    pygame.display.set_caption("Snake — Space Edition")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 22)
    big_font = pygame.font.SysFont("consolas", 36)

    # Starfield layers: many small (slow), fewer medium, few big (faster)
    stars_small  = make_stars(160, 1, (0.05, 0.12))
    stars_medium = make_stars(80,  2, (0.12, 0.20))
    stars_big    = make_stars(28,  3, (0.20, 0.35))
    star_layers = [stars_small, stars_medium, stars_big]
    drift = 0.0  # parallax offset

    # Snake init (center)
    start = (GRID_SIZE // 2, GRID_SIZE // 2)
    snake = deque([start, (start[0] - 1, start[1]), (start[0] - 2, start[1])])
    direction = next_direction = "RIGHT"

    apple = spawn_apple(snake)
    score = 0
    high_score = load_high_score()
    game_over = False

    while True:
        # ----- Events -----
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w) and direction != OPPOSITE["UP"]:
                    next_direction = "UP"
                elif event.key in (pygame.K_DOWN, pygame.K_s) and direction != OPPOSITE["DOWN"]:
                    next_direction = "DOWN"
                elif event.key in (pygame.K_LEFT, pygame.K_a) and direction != OPPOSITE["LEFT"]:
                    next_direction = "LEFT"
                elif event.key in (pygame.K_RIGHT, pygame.K_d) and direction != OPPOSITE["RIGHT"]:
                    next_direction = "RIGHT"

                if game_over and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    start = (GRID_SIZE // 2, GRID_SIZE // 2)
                    snake = deque([start, (start[0]-1, start[1]), (start[0]-2, start[1])])
                    direction = next_direction = "RIGHT"
                    apple = spawn_apple(snake)
                    score = 0
                    game_over = False

                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

        # ----- Update -----
        if not game_over:
            direction = next_direction
            dx, dy = DIRECTIONS[direction]
            head_x, head_y = snake[0]
            new_head = (head_x + dx, head_y + dy)

            # collisions
            if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
                game_over = True
            elif new_head in snake:
                game_over = True
            else:
                snake.appendleft(new_head)
                if apple is not None and new_head == apple:
                    score += 1
                    apple = spawn_apple(snake)
                else:
                    snake.pop()

            if apple is None and not game_over:
                game_over = True

            if game_over and score > high_score:
                high_score = score
                save_high_score(high_score)

        # starfield animation timing
        t = pygame.time.get_ticks() / 1000.0
        drift += 0.6  # overall drift speed (px/frame)

        # ----- Draw -----
        screen.fill(BG_COLOR)
        draw_starfield(screen, star_layers, t, drift)

        # apple & snake
        if apple is not None:
            draw_cell(screen, apple[0], apple[1], APPLE_COLOR)
        for (x, y) in snake:
            draw_cell(screen, x, y, SNAKE_COLOR)

        # HUD
        draw_text(screen, f"Score: {score}", (10, 8), font)
        hs = f"High Score: {high_score}"
        draw_text(screen, hs, (WIDTH - font.size(hs)[0] - 10, 8), font)

        # Game over overlay
        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            screen.blit(overlay, (0, 0))
            msg = "You Win!" if apple is None else "Game Over"
            msg2 = "Press R / Space / Enter to restart"
            msg3 = "Esc to quit"
            screen.blit(big_font.render(msg, True, (255, 255, 255)),
                        ((WIDTH - big_font.size(msg)[0]) // 2, HEIGHT // 2 - 40))
            screen.blit(font.render(msg2, True, (230, 230, 230)),
                        ((WIDTH - font.size(msg2)[0]) // 2, HEIGHT // 2 + 5))
            screen.blit(font.render(msg3, True, (200, 200, 200)),
                        ((WIDTH - font.size(msg3)[0]) // 2, HEIGHT // 2 + 35))

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
