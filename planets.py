import time
from dataclasses import dataclass
from sphere_renderer import SphereRenderer, overlay

BASE_SIZE = 0.5     # planet diameter at 1.0x zoom, as a fraction of the window height
SLIDE_TIME = 0.4    # seconds a swipe animation takes


@dataclass
class Planet:
    name: str
    renderer: SphereRenderer
    seconds_per_turn: float     # lower = spins faster


def load_planets():
    return [
        Planet("Earth",   SphereRenderer("img/earth-flat.jpg",    tilt_deg=23.4), 20),
        Planet("Moon",    SphereRenderer("img/moon_flat.jpg",     tilt_deg=1.5),  40),
        Planet("Jupiter", SphereRenderer("img/jupyter-flat.jpeg", tilt_deg=3.1),  10),
    ]


class PlanetCarousel:
    def __init__(self, planets):
        self.planets = planets
        self.selected = 0
        self.previous = None
        self.slide_start = 0.0
        self.slide_dir = 0            # +1: new planet comes in from the right, -1: from the left
        self.start_time = time.monotonic()
        self.position = (0.5, 0.5)
        self.last_center = (0,0)
        self.last_radius = 0

    @property
    def current(self):
        return self.planets[self.selected]

    def next(self):
        self._switch(+1)

    def prev(self):
        self._switch(-1)

    def _switch(self, step):
        self.previous = self.selected
        self.selected = (self.selected + step) % len(self.planets)
        self.slide_start = time.monotonic()
        self.slide_dir = step

    def draw(self, frame, scale):
        h, w = frame.shape[:2]
        cx, cy = int(self.position[0] * w), int(self.position[1] * h)
        size = int(BASE_SIZE * h * scale)
        self.last_center = (cx, cy)
        self.last_radius = size // 2
        now = time.monotonic()

        # how far through the slide we are: 0 = just swiped, 1 = finished
        progress = min(1.0, (now - self.slide_start) / SLIDE_TIME)
        eased = 1 - (1 - progress) ** 3          # starts fast, slows down gently at the end
        offset = int(self.slide_dir * w * (1 - eased))

        if progress < 1 and self.previous is not None:
            old_x = cx + offset - self.slide_dir * w   # old planet slides out the other side
            self._draw_one(frame, self.planets[self.previous], size, (old_x, cy), now)
        self._draw_one(frame, self.current, size, (cx + offset, cy), now)

    def _draw_one(self, frame, planet, size, center, now):
        spin = (now - self.start_time) / planet.seconds_per_turn
        img, alpha = planet.renderer.render(size, spin)
        overlay(frame, img, alpha, center)