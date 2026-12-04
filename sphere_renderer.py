import math
import cv2
import numpy as np

LIGHT_DIR = np.array([-0.5, -0.4, 0.75])      # light comes from upper-left, in front
LIGHT_DIR = LIGHT_DIR / np.linalg.norm(LIGHT_DIR)
AMBIENT = 0.12                                 # how bright the dark side is (0 = black)


class SphereRenderer:
    def __init__(self, texture_path, tilt_deg=0.0):
        texture = cv2.imread(texture_path)
        if texture is None:
            raise FileNotFoundError(f"Could not load texture: {texture_path}")
        self.texture = texture
        self.tilt = math.radians(tilt_deg)
        self.size = None   # diameter the geometry below was built for

    def _build(self, size):
        """Work out, once per size, which texture pixel each sphere pixel shows."""
        self.size = size
        r = size / 2

        # shrink the texture to roughly what this size can show, so it doesn't shimmer
        tex_w = min(self.texture.shape[1], max(64, int(math.pi * size)))
        self.tex = cv2.resize(self.texture, (tex_w, tex_w // 2), interpolation=cv2.INTER_AREA)
        self.tex_w = tex_w

        # every pixel in a size x size square, as -1..1 coordinates (y points down)
        ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
        x = (xs + 0.5 - r) / r
        y = (ys + 0.5 - r) / r
        d2 = x * x + y * y
        z = np.sqrt(np.clip(1.0 - d2, 0.0, 1.0))      # how far the surface bulges toward us

        # soft 1-pixel edge so the circle isn't jagged
        self.alpha = np.clip((1.0 - np.sqrt(d2)) * r, 0.0, 1.0).astype(np.float32)

        # lighting: brighter where the surface faces the light
        facing = np.clip(x * LIGHT_DIR[0] + y * LIGHT_DIR[1] + z * LIGHT_DIR[2], 0.0, 1.0)
        self.shade = (AMBIENT + (1.0 - AMBIENT) * facing).astype(np.float32)[..., None]

        # tilt the planet's axis by rotating x, y around the view direction
        c, s = math.cos(self.tilt), math.sin(self.tilt)
        xt = x * c + y * s
        yt = -x * s + y * c

        # point on sphere -> latitude / longitude -> texture pixel
        lat = np.arcsin(np.clip(-yt, -1.0, 1.0))           # -pi/2 (south) .. pi/2 (north)
        lon = np.arctan2(xt, z)                            # -pi .. pi, 0 faces us
        self.base_u = ((lon / (2 * math.pi) + 0.5) * tex_w).astype(np.float32)
        self.map_y = np.clip((0.5 - lat / math.pi) * (tex_w // 2), 0, tex_w // 2 - 1).astype(np.float32)

    def render(self, size, spin):
        """Return (image, alpha) for a sphere `size` pixels wide, turned by `spin` (in turns)."""
        size = max(8, int(size))
        if size != self.size:
            self._build(size)
        map_x = (self.base_u - spin * self.tex_w) % self.tex_w
        img = cv2.remap(self.tex, map_x, self.map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        img = (img.astype(np.float32) * self.shade).astype(np.uint8)
        return img, self.alpha


def overlay(frame, img, alpha, center):
    """Blend img onto frame centred at `center`, cutting off whatever falls outside the frame."""
    fh, fw = frame.shape[:2]
    h, w = img.shape[:2]
    x0, y0 = center[0] - w // 2, center[1] - h // 2
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + w, fw), min(y0 + h, fh)
    if fx0 >= fx1 or fy0 >= fy1:
        return                                             # entirely off screen
    ix0, iy0 = fx0 - x0, fy0 - y0
    ix1, iy1 = ix0 + (fx1 - fx0), iy0 + (fy1 - fy0)
    a = alpha[iy0:iy1, ix0:ix1, None]
    region = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    blended = region * (1 - a) + img[iy0:iy1, ix0:ix1].astype(np.float32) * a
    frame[fy0:fy1, fx0:fx1] = blended.astype(np.uint8)