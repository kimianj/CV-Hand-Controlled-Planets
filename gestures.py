import math
from dataclasses import dataclass
import time
from collections import deque

pinch_on = 0.25
pinch_off = 0.35

min_scale = 0.3
max_scale = 3.0
smoothing = 0.25

swipe_window = 0.3      # seconds of history to look at
swipe_distance = 0.25   # fraction of screen width the palm must move
swipe_cooldown = 0.6    # seconds to ignore swipes after one is detected

swipe_grace = 0.15   # seconds the hand can vanish without resetting the swipe
swipe_rearm = 0.05   # the hand must move less than this (fraction of width) to count as settled

grab_margine = 1.15

@dataclass
class PinchState:
    is_pinching: bool 
    ratio: float 
    point: tuple[int, int]

def pinch_ratio(hand):
    p = hand.points
    hand_size = math.dist(p[0], p[9])
    if hand_size == 0:
        return None
    return math.dist(p[4], p[8]) / hand_size

class PinchDetector:
    def __init__(self):
        self.pinching = {}

    def update(self, hands):
        results = {}
        for hand in hands:
            ratio = pinch_ratio(hand)
            if ratio is None:
                continue

            # decide whether this hand is pinching now
            was_pinching = self.pinching.get(hand.label, False)   # False if we haven't seen this hand yet
            if not was_pinching and ratio < pinch_on:
                is_pinching = True
                print(f"{hand.label} hand started pinching")
            elif was_pinching and ratio > pinch_off:
                is_pinching = False
                print(f"{hand.label} hand stopped pinching")
            else:
                is_pinching = was_pinching                        # in the gap between thresholds, so no change
            self.pinching[hand.label] = is_pinching

            # build this hand's result
            p = hand.points
            point = ((p[4][0] + p[8][0]) // 2, (p[4][1] + p[8][1]) // 2)
            results[hand.label] = PinchState(is_pinching, ratio, point)

        # forget hands that left the frame
        for label in list(self.pinching):
            if label not in results:
                del self.pinching[label]

        return results



class ZoomGestures:
    def __init__(self):
        self.scale = 1.0
        self.smooth_scale = 1.0
        self.active = False
        self.start_distance = 0.0
        self.start_scale = 1.0

    def update(self, pinches):
        left = pinches.get("Left")
        right = pinches.get("Right")
        both_pinching = left and right and left.is_pinching and right.is_pinching
        if both_pinching:
            distance = math.dist(left.point, right.point)
            if not self.active:
                self.active = True
                self.start_distance = max(distance, 1)
                self.start_scale = self.scale
            new_scale = self.start_scale * (distance / self.start_distance)
            self.scale = max(min_scale, min(max_scale, new_scale))
        else:
            if self.active:
                print(f"Zoom gesture ended. Final scale: {self.scale:.2f}")
            self.active = False
        self.smooth_scale += (self.scale - self.smooth_scale) * smoothing
        return self.smooth_scale



class SwipeDetector:
    def __init__(self):
        self.history = deque()        # (time, x) pairs
        self.cooldown_until = 0.0
        self.last_seen = 0.0          # when we last saw exactly one hand
        self.armed = True             # can a swipe count right now?

    def update(self, hands, pinches, zoom_active, frame_width):
        now = time.monotonic()

        # two hands, zooming or pinching: not a swipe
        if len(hands) > 1 or zoom_active or any(s.is_pinching for s in pinches.values()):
            self.history.clear()
            return None

        # no hand: only reset if it's been gone longer than a blink
        if len(hands) == 0:
            if now - self.last_seen > swipe_grace:
                self.history.clear()
            return None
        self.last_seen = now

        # palm centre as a fraction of screen width
        p = hands[0].points
        palm_x = sum(p[i][0] for i in (0, 5, 9, 13, 17)) / 5 / frame_width
        self.history.append((now, palm_x))
        while self.history and now - self.history[0][0] > swipe_window:
            self.history.popleft()
        moved = palm_x - self.history[0][1]

        # after a swipe: wait for the cooldown AND for the hand to settle
        if not self.armed:
            settled = (now - self.history[0][0] > swipe_window * 0.6
                       and abs(moved) < swipe_rearm)
            if now >= self.cooldown_until and settled:
                self.armed = True
            return None

        if abs(moved) > swipe_distance:
            self.history.clear()
            self.armed = False
            self.cooldown_until = now + swipe_cooldown
            return "right" if moved > 0 else "left"
        return None

class GrabGesture:
    def __init__(self):
        self.hand = None
        self.offset = (0,0)
        self.was_pinching = {}

    def update(self, pinches, zoom_active, planet_center, planet_radius):
        started = {label for label, s in pinches.items()
                if s.is_pinching and not self.was_pinching.get(label, False)}
        self.was_pinching = {label: s.is_pinching for label, s in pinches.items()}

        # zoom wins: let go
        if zoom_active:
            self.hand = None
            return None

        # already holding: follow the pinch, or let go if it ended
        if self.hand is not None:
            state = pinches.get(self.hand)
            if state is None or not state.is_pinching:
                self.hand = None
                return None
            return (state.point[0] + self.offset[0], state.point[1] + self.offset[1])

        # not holding: only a pinch that started on the planet grabs it
        for label in started:
            point = pinches[label].point
            if math.dist(point, planet_center) <= planet_radius * grab_margine:
                self.hand = label
                self.offset = (planet_center[0] - point[0], planet_center[1] - point[1])  # saved once
                return planet_center
        return None