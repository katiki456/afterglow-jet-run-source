"""Afterglow simulation. Coordinates are relative to the center of the course."""
from dataclasses import dataclass, field
from math import ceil, dist, exp

DURATION = 60
SPACING = 2.6


@dataclass(frozen=True)
class Level:
    pace: float
    radius: float
    spread: float


LEVELS = (Level(1, .205, .85), Level(1.15, .19, 1), Level(1.3, .175, 1.1))
COURSE = ((0, 0), (.21, .13), (.47, -.14), (.14, -.32), (-.25, -.21),
          (-.49, .09), (-.17, .3), (.22, .17), (.5, -.17), (.04, -.26),
          (-.35, .08), (-.21, .31))


def clamp(value, limit):
    return max(-limit, min(limit, value))


@dataclass
class Game:
    level: int = 0
    scores: list = field(default_factory=list)
    mode: str = 'ready'
    x: float = 0
    y: float = 0
    vx: float = 0
    vy: float = 0
    z: float = SPACING
    elapsed: float = 0
    travel: float = 0
    boost: float = 0
    turbo: bool = False
    passed: int = 0
    hits: int = 0
    flash: float = 0
    hit: bool = False
    target: tuple = None
    finger: tuple = None
    keys: set = field(default_factory=set)

    @property
    def config(self):
        return LEVELS[self.level]

    def gate(self, offset=0):
        lap, i = divmod(self.passed + offset, len(COURSE))
        a, b = COURSE[i]
        if (lap % 2 == 1) != (self.level == 1):
            a = -a
        if self.level == 2:
            b = -b
        return a * self.config.spread, b * self.config.spread

    def stop(self, mode):
        self.mode = mode
        self.keys.clear()
        self.finger = self.target = None
        self.turbo = False

    def command(self, action, *args):
        if action == 'restart' or (action == 'start' and self.mode in ('between', 'done')):
            index = self.level if action == 'restart' else (self.level + 1) % len(LEVELS)
            self.__init__(index, self.scores[:index], 'fly')
        elif action == 'start' and self.mode in ('ready', 'paused'):
            self.mode = 'fly'
        elif action == 'pause' and self.mode == 'paused':
            self.mode = 'fly'
        elif self.mode != 'fly':
            return
        elif action in ('pause', 'blur'):
            self.stop('paused')
        elif action == 'boost':
            self.turbo = not self.turbo
        elif action == 'keys':
            self.keys = set(args)
        elif action == 'down':
            # Pointer coordinates relative to the center of the screen in canvas units.
            px, py, tolerance, gate_id = args
            self.finger = (px, py, self.x, self.y)
            a, b = self.gate()
            scale = 1 / (1 + self.z * 1.8)
            center = ((a-self.x)*scale, (b-self.y)*scale - .22*(1-scale))
            if gate_id == self.passed and dist((px, py), center) < max(
                    tolerance, self.config.radius * scale * 1.45):
                self.target = (a, b)
        elif action == 'drag' and self.finger:
            px, py = args
            left, top, x, y = self.finger
            self.target = (clamp(x + 3*(px-left), .65), clamp(y + 3*(py-top), .46))
        elif action == 'up':
            self.finger = None

    def advance(self, seconds):
        remaining = min(seconds, DURATION - self.elapsed)
        while remaining > 0 and self.mode == 'fly':
            dt = min(1/60, remaining)
            self.step(dt)
            remaining -= dt
        if self.mode == 'fly' and self.elapsed >= DURATION - 1e-9:
            self.elapsed = DURATION
            self.flash = 0
            self.scores.append(self.hits)
            self.stop('done' if self.level + 1 == len(LEVELS) else 'between')

    def step(self, dt):
        keys = self.keys
        fast = self.turbo or bool(keys & {'ShiftLeft', 'ShiftRight'})
        self.boost += (fast - self.boost) * (1 - exp(-5*dt))
        dx = bool(keys & {'ArrowRight','KeyD'}) - bool(keys & {'ArrowLeft','KeyA'})
        dy = bool(keys & {'ArrowDown','KeyS'}) - bool(keys & {'ArrowUp','KeyW'})
        pos = self.x, self.y
        gate = self.gate()
        if dx or dy:
            self.target = None
        elif not self.finger and (not self.target or dist(pos, self.target) < .01):
            if dist(pos, gate) < self.config.radius + .015:
                self.target = gate
        ease = 1 - exp(-9*dt)
        stride = .55 * dt
        if self.target:
            self.x += (self.target[0]-self.x)*ease
            self.y += (self.target[1]-self.y)*ease
        else:
            self.x = clamp(self.x + dx*stride, .65)
            self.y = clamp(self.y + dy*stride, .46)
        self.vx += (clamp((self.x-pos[0])/stride, 1)-self.vx)*ease
        self.vy += (clamp((self.y-pos[1])/stride, 1)-self.vy)*ease
        move = dt * self.config.pace * (1 + .7*self.boost)
        self.travel += move
        self.elapsed += dt
        self.flash -= dt
        self.z -= move
        if self.z <= 1e-9:
            self.hit = dist((self.x, self.y), gate) <= self.config.radius
            self.hits += self.hit
            self.passed += 1
            self.target = None
            self.flash = .65
            self.z += SPACING

    def view(self):
        return dict(mode=self.mode, level=self.level, scores=self.scores,
                    x=self.x, y=self.y, vx=self.vx, vy=self.vy, z=self.z,
                    travel=self.travel, boost=self.boost, turbo=self.turbo,
                    hits=self.hits, passed=self.passed, flash=self.flash, hit=self.hit,
                    remaining=ceil(DURATION-self.elapsed), radius=self.config.radius,
                    speed=round(self.config.pace*(540 + 378*self.boost)),
                    gates=[(*self.gate(i), self.z + i*SPACING) for i in range(4)],
                    aligned=dist((self.x, self.y), self.gate()) <= self.config.radius)
