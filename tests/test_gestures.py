import unittest

from gesture_dino.controller import GameController
from gesture_dino.gestures import GestureAction, GestureRecognizer, Landmark


def hand_pose(kind: str):
    lm = [Landmark(0.5, 0.8) for _ in range(21)]
    lm[0] = Landmark(0.5, 0.82)
    lm[1] = Landmark(0.40, 0.68)
    lm[2] = Landmark(0.35, 0.60)
    lm[3] = Landmark(0.30, 0.56)
    lm[4] = Landmark(0.24, 0.54)

    bases = {
        "index": (5, 6, 7, 8, 0.36),
        "middle": (9, 10, 11, 12, 0.46),
        "ring": (13, 14, 15, 16, 0.56),
        "pinky": (17, 18, 19, 20, 0.66),
    }

    def set_finger(name, extended):
        mcp, pip, dip, tip, x = bases[name]
        lm[mcp] = Landmark(x, 0.58)
        if extended:
            lm[pip] = Landmark(x, 0.42)
            lm[dip] = Landmark(x, 0.30)
            lm[tip] = Landmark(x, 0.18)
        else:
            lm[pip] = Landmark(x, 0.62)
            lm[dip] = Landmark(x, 0.67)
            lm[tip] = Landmark(x, 0.71)

    if kind == "open":
        for name in bases:
            set_finger(name, True)
        lm[1] = Landmark(0.37, 0.64)
        lm[2] = Landmark(0.28, 0.54)
        lm[3] = Landmark(0.18, 0.46)
        lm[4] = Landmark(0.10, 0.38)
    elif kind == "fist":
        for name in bases:
            set_finger(name, False)
        lm[2] = Landmark(0.36, 0.60)
        lm[3] = Landmark(0.46, 0.63)
        lm[4] = Landmark(0.57, 0.66)
    elif kind == "three":
        set_finger("index", True)
        set_finger("middle", True)
        set_finger("ring", True)
        set_finger("pinky", False)
        lm[2] = Landmark(0.36, 0.60)
        lm[3] = Landmark(0.46, 0.63)
        lm[4] = Landmark(0.57, 0.66)
    elif kind == "thumbs_up":
        for name in bases:
            set_finger(name, False)
        lm[2] = Landmark(0.34, 0.60)
        lm[3] = Landmark(0.34, 0.42)
        lm[4] = Landmark(0.34, 0.22)
    elif kind == "v":
        set_finger("index", True)
        set_finger("middle", True)
        set_finger("ring", False)
        set_finger("pinky", False)
        lm[2] = Landmark(0.36, 0.60)
        lm[3] = Landmark(0.46, 0.63)
        lm[4] = Landmark(0.57, 0.66)
    else:
        raise ValueError(kind)

    return lm


class GestureClassificationTests(unittest.TestCase):
    def setUp(self):
        self.recognizer = GestureRecognizer(history_size=3, required_votes=1)

    def test_open_palm_maps_to_jump(self):
        action, fingers = self.recognizer.classify(hand_pose("open"))
        self.assertEqual(action, GestureAction.JUMP)
        self.assertEqual(fingers.non_thumb_count, 4)

    def test_fist_maps_to_duck(self):
        action, fingers = self.recognizer.classify(hand_pose("fist"))
        self.assertEqual(action, GestureAction.DUCK)
        self.assertEqual(fingers.non_thumb_count, 0)

    def test_three_fingers_maps_to_restart(self):
        action, fingers = self.recognizer.classify(hand_pose("three"))
        self.assertEqual(action, GestureAction.RESTART)
        self.assertTrue(fingers.index)
        self.assertTrue(fingers.middle)
        self.assertTrue(fingers.ring)
        self.assertFalse(fingers.pinky)

    def test_thumbs_up_maps_to_none(self):
        action, fingers = self.recognizer.classify(hand_pose("thumbs_up"))
        self.assertEqual(action, GestureAction.NONE)
        self.assertTrue(fingers.thumb_up)

    def test_v_sign_maps_to_pause(self):
        action, fingers = self.recognizer.classify(hand_pose("v"))
        self.assertEqual(action, GestureAction.PAUSE)
        self.assertTrue(fingers.index)
        self.assertTrue(fingers.middle)
        self.assertFalse(fingers.ring)
        self.assertFalse(fingers.pinky)


class GestureSmoothingTests(unittest.TestCase):
    def test_pause_is_edge_triggered_not_repeated_while_held(self):
        recognizer = GestureRecognizer(history_size=3, required_votes=2, cooldown_s=0.4)
        pose = hand_pose("v")

        first = recognizer.update(pose, now=1.00)
        second = recognizer.update(pose, now=1.05)
        third = recognizer.update(pose, now=1.10)
        fourth = recognizer.update(pose, now=1.50)

        self.assertEqual(first.triggered_action, GestureAction.NONE)
        self.assertEqual(second.triggered_action, GestureAction.PAUSE)
        self.assertEqual(third.triggered_action, GestureAction.NONE)
        self.assertEqual(fourth.triggered_action, GestureAction.NONE)

    def test_action_can_retrigger_after_returning_to_none_and_cooldown(self):
        recognizer = GestureRecognizer(history_size=3, required_votes=2, cooldown_s=0.4)
        pose = hand_pose("open")

        recognizer.update(pose, now=1.00)
        first = recognizer.update(pose, now=1.05)
        recognizer.update(None, now=1.20)
        recognizer.update(None, now=1.25)
        recognizer.update(pose, now=1.60)
        second = recognizer.update(pose, now=1.65)

        self.assertEqual(first.triggered_action, GestureAction.JUMP)
        self.assertEqual(second.triggered_action, GestureAction.JUMP)


class ControllerTests(unittest.TestCase):
    def test_duck_is_continuous_but_jump_is_event_based(self):
        controller = GameController()
        recognizer = GestureRecognizer(history_size=2, required_votes=1)

        duck_result = recognizer.update(hand_pose("fist"), now=0.0)
        duck_controls = controller.from_gesture(duck_result)
        self.assertTrue(duck_controls.duck)
        self.assertTrue(duck_controls.source)

        jump_result = recognizer.update(hand_pose("open"), now=1.0)
        jump_controls = controller.from_gesture(jump_result)
        self.assertTrue(jump_controls.jump)
        self.assertFalse(jump_controls.duck)


if __name__ == "__main__":
    unittest.main()
