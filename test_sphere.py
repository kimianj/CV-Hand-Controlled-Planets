import time
import cv2
import numpy as np
from sphere_renderer import SphereRenderer, overlay

planet = SphereRenderer("img/earth-flat.jpg", tilt_deg=23.4)
start = time.monotonic()

while True:
    spin = (time.monotonic() - start) / 20        # one full turn every 20 seconds
    canvas = np.full((600, 600, 3), 20, np.uint8) # dark grey background
    img, alpha = planet.render(400, spin)
    overlay(canvas, img, alpha, (300, 300))
    cv2.imshow("Sphere test", canvas)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cv2.destroyAllWindows()