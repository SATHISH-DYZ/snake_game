import pygame
import numpy as np
from pygame import Surface
import random

class SnakeGame:
    def __init__(self, width=400, height=400, block=20):
        pygame.init()
        self.width = width
        self.height = height
        self.block = block
        self.surface = Surface((self.width, self.height))
        self.reset()

    def reset(self):
        self.snake = [(self.width//2, self.height//2)]
        self.dir = (self.block, 0)
        self.score = 0
        self.spawn_food()
        self.game_over = False

    def spawn_food(self):
        x = random.randrange(0, self.width//self.block) * self.block
        y = random.randrange(0, self.height//self.block) * self.block
        self.food = (x, y)
        if self.food in self.snake:
            self.spawn_food()

    def set_direction(self, dstr):
        if dstr == "UP" and self.dir != (0, self.block):
            self.dir = (0, -self.block)
        elif dstr == "DOWN" and self.dir != (0, -self.block):
            self.dir = (0, self.block)
        elif dstr == "LEFT" and self.dir != (self.block, 0):
            self.dir = (-self.block, 0)
        elif dstr == "RIGHT" and self.dir != (-self.block, 0):
            self.dir = (self.block, 0)

    def step(self):
        if self.game_over:
            return
        head = self.snake[0]
        new_head = (head[0] + self.dir[0], head[1] + self.dir[1])
        if (new_head[0] < 0 or new_head[0] >= self.width or
            new_head[1] < 0 or new_head[1] >= self.height or
            new_head in self.snake):
            self.game_over = True
            return
        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.spawn_food()
        else:
            self.snake.pop()

    def render(self):
        self.surface.fill((0,0,0))
        for s in self.snake:
            pygame.draw.rect(self.surface, (0,255,0), (s[0], s[1], self.block, self.block))
        pygame.draw.rect(self.surface, (255,0,0), (self.food[0], self.food[1], self.block, self.block))
        font = pygame.font.Font(None, 28)
        text = font.render(f"Score: {self.score}", True, (255,255,255))
        self.surface.blit(text, (5,5))
        if self.game_over:
            go = font.render("GAME OVER - Press R to Restart", True, (255,255,255))
            self.surface.blit(go, (40, self.height//2 - 10))
        arr = pygame.surfarray.array3d(self.surface)
        arr = np.transpose(arr, (1,0,2))  # to HxWx3
        return arr
