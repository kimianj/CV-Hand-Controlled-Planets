# Hand-Controlled Planets

Explore 3D planets with your hands through a webcam. Pinch with both hands to zoom in and out, and swipe to move between planets.

Inspired by Chris Oh.

## Features

- **Hand tracking:** follows up to two hands, with 21 points on each, using MediaPipe.
- **Two-hand zoom:** pinch with both hands and move them apart to make the planet bigger, or together to make it smaller.
- **Swipe to switch:** a quick sideways swipe with one open hand slides to the next or previous planet.
- **3D planets from flat images:** flat planet maps are wrapped onto a sphere, which spins, has a tilted axis and is lit from one side. No 3D engine needed.

## Requirements

- A webcam
- Python 3 (developed with Python 3.15)
- OpenCV, MediaPipe and NumPy (installed in the steps below)

## Setup

```bash
git clone https://github.com/kimianj/CV-Hand-Controlled-Planets.git
cd CV-Hand-Controlled-Planets

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The hand-tracking model is included at `models/hand_landmarker.task`. If it's missing, download it with:

```bash
mkdir -p models && curl -L -o models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
```

## Run

```bash
python main.py
```

On macOS, the first run asks for permission to use the camera. If the window doesn't open, allow camera access for your terminal or editor in System Settings → Privacy & Security → Camera.

## Controls

| Gesture or key | Action |
|---|---|
| Pinch with both hands, move them apart | Zoom in |
| Pinch with both hands, move them together | Zoom out |
| Swipe one open hand left | Next planet |
| Swipe one open hand right | Previous planet |
| `h` | Show or hide the hand skeleton and pinch readout |
| `q` | Quit |

To swipe the same direction twice, pause briefly between swipes.

## How it works

1. **Hand tracking.** Each webcam frame is mirrored and passed to MediaPipe's Hand Landmarker, which returns 21 points per hand and whether it's the left or right hand.
2. **Pinch.** The distance from thumb tip to index tip is divided by the size of the hand (wrist to middle-finger knuckle), so a pinch reads the same near or far from the camera. Separate on and off thresholds stop it flickering.
3. **Zoom.** When both hands start pinching, the distance between them is recorded. After that, the planet's size changes in proportion to how much that distance grows or shrinks, and is smoothed so it doesn't jitter.
4. **Swipe.** The palm's horizontal position is tracked over the last 0.3 seconds. Moving more than a quarter of the screen width in that time counts as a swipe. A swipe isn't counted while pinching or zooming, and the hand has to settle before the next swipe counts, so bringing your hand back doesn't swipe the other way.
5. **3D sphere.** For each pixel inside the planet's circle, the code works out the point on the sphere it shows, turns that into latitude and longitude, and looks up the matching pixel in the flat map with `cv2.remap`. Shading comes from how much the surface faces a light direction. Spinning just shifts the longitude.

## Project structure

```
main.py              Main loop: camera → hand tracking → gestures → drawing
hand_tracker.py      MediaPipe wrapper: finds hands and draws their skeletons
gestures.py          Pinch, two-hand zoom and swipe detection, with tuning settings at the top
sphere_renderer.py   Wraps a flat planet map onto a lit, spinning sphere
planets.py           List of planets, switching between them and the slide animation
test_sphere.py       Shows one spinning planet without the camera, for testing textures
img/                 Planet maps
models/              MediaPipe hand-tracking model
```

## Adding a planet

1. Find an equirectangular map of the planet: a flat image exactly twice as wide as it is tall (for example 2048×1024). A photo of the planet won't work.
2. Put it in `img/`.
3. Add a line to `load_planets()` in `planets.py`:

   ```python
   Planet("Mars", SphereRenderer("img/mars-flat.jpg", tilt_deg=25.2), 21),
   ```

   The arguments are the name shown on screen, the map file, the axis tilt in degrees, and how many seconds one full turn takes.

## Tuning

All gesture settings are at the top of `gestures.py`:

| Setting | What it does |
|---|---|
| `pinch_on`, `pinch_off` | How closed your fingers must be to start and stop a pinch |
| `min_scale`, `max_scale` | Smallest and largest zoom |
| `smoothing` | How quickly the planet's size follows your hands (lower is smoother but slower) |
| `swipe_distance` | How far your hand must move to count as a swipe, as a fraction of the screen width |
| `swipe_window` | How quickly that movement must happen, in seconds |
| `swipe_cooldown` | Minimum time between swipes, in seconds |

Planet size and the slide speed are set by `BASE_SIZE` and `SLIDE_TIME` in `planets.py`. The light direction and the brightness of the dark side are set by `LIGHT_DIR` and `AMBIENT` in `sphere_renderer.py`.

## Credits

- Inspired by Chris Oh.
- Hand tracking by [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker).
