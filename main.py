import cv2
from gestures import PinchDetector, SwipeDetector, ZoomGestures, GrabGesture
from hand_tracker import HandTracker
from planets import PlanetCarousel, load_planets

WINDOW = "Planets"


def draw_debug(frame, hands, pinches, zoom, zoom_scale, tracker):
    """Hand skeletons, pinch circles and the zoom readout. Press 'h' to hide them."""
    tracker.draw(frame, hands)
    for label, state in pinches.items():
        color = (0, 255, 0) if state.is_pinching else (160, 160, 160)
        cv2.circle(frame, state.point, 12, color, 3)
        cv2.putText(frame, f"{state.ratio:.2f}", (state.point[0] + 15, state.point[1]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    if zoom.active:
        cv2.line(frame, pinches["Left"].point, pinches["Right"].point, (0, 255, 255), 2)
    cv2.putText(frame, f"Zoom: {zoom_scale:.2f}x", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)


def draw_name(frame, name):
    h, w = frame.shape[:2]
    (text_w, _), _ = cv2.getTextSize(name, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 3)
    cv2.putText(frame, name, ((w - text_w) // 2, h - 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)


def run():
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        print("Error: Could not open webcam.")
        return

    tracker = HandTracker(model_path="models/hand_landmarker.task")
    pinch = PinchDetector()
    zoom = ZoomGestures()
    swipe = SwipeDetector()
    carousel = PlanetCarousel(load_planets())
    grab = GrabGesture()
    show_debug = True

    while True:
        ret, frame = camera.read()
        if not ret:
            print("Error: Could not read frame.")
            break
        frame = cv2.flip(frame, 1)

        # 1. read the hands from the clean camera image, before anything is drawn on it
        hands = tracker.detect(frame)
        pinches = pinch.update(hands)
        zoom_scale = zoom.update(pinches)

        h, w = frame.shape[:2]
        new_center = grab.update(pinches, zoom.active, carousel.last_center, carousel.last_radius)
        if new_center is not None:
            carousel.position = (new_center[0] / w, new_center[1] / h)


        direction = swipe.update(hands, pinches, zoom.active, frame.shape[1])
        if direction == "left":
            carousel.next()
        elif direction == "right":
            carousel.prev()

        # 2. draw: planet first, so hands and text appear on top of it
        carousel.draw(frame, zoom_scale)
        if grab.hand is not None:
             cv2.circle(frame, carousel.last_center, carousel.last_radius + 8, (255, 255, 255), 2)
        if show_debug:
            draw_debug(frame, hands, pinches, zoom, zoom_scale, tracker)
        draw_name(frame, carousel.current.name)

       

        cv2.imshow(WINDOW, frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        if key == ord('h'):
            show_debug = not show_debug
        if key == ord('r'):
            carousel.position = (0.5, 0.5)  # reset position
            zoom.scale = 1.0                  # reset zoom
            zoom.smooth_scale = 1.0

    tracker.close()
    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    run()