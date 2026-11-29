import unittest
from unittest.mock import Mock

from face_capture.engines import DemoEngine, make_engine
from face_capture.session import CaptureError, Session


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.session = Session(DemoEngine())

    def test_comparison_requires_reference(self):
        with self.assertRaises(CaptureError):
            self.session.compare(0.2)
        self.assertEqual(self.session.attempts, 0)

    def test_reference_cannot_be_replaced_silently(self):
        self.session.enroll(0.0)
        with self.assertRaises(CaptureError):
            self.session.enroll(0.8)
        self.assertTrue(self.session.compare(0.2).compatible)

    def test_simulated_near_and_far(self):
        self.session.enroll(0.0)
        self.assertTrue(self.session.compare(0.2).compatible)
        self.assertFalse(self.session.compare(0.8).compatible)
        self.assertEqual(self.session.attempts, 2)

    def test_clear_discards_reference_and_counters(self):
        self.session.enroll(0.0)
        self.session.compare(0.2)
        self.session.clear()
        self.assertFalse(self.session.ready)
        self.assertEqual(self.session.attempts, 0)
        with self.assertRaises(CaptureError):
            self.session.compare(0.2)

    def test_invalid_enrollment_does_not_change_state(self):
        with self.assertRaises(CaptureError):
            self.session.enroll(0.9)
        self.assertFalse(self.session.ready)

    def test_invalid_comparison_does_not_increment_count(self):
        self.session.enroll(0.0)
        with self.assertRaises(CaptureError):
            self.session.compare(0.9)
        self.assertEqual(self.session.attempts, 0)

    def test_invalid_distance(self):
        engine = Mock()
        engine.threshold = 0.5
        engine.sample.side_effect = lambda frame: frame
        session = Session(engine)
        session.enroll(0)
        for distance in (float("nan"), float("inf"), -1):
            engine.distance.return_value = distance
            with self.subTest(distance=distance), self.assertRaises(CaptureError):
                session.compare(1)
        self.assertEqual(session.attempts, 0)

    def test_threshold_is_strict(self):
        engine = Mock()
        engine.threshold = 0.5
        engine.sample.side_effect = lambda frame: frame
        engine.distance.return_value = 0.5
        session = Session(engine)
        session.enroll(0)
        self.assertFalse(session.compare(1).compatible)

    def test_invalid_engine_configuration(self):
        engine = Mock(threshold=0)
        with self.assertRaises(ValueError):
            Session(engine)
        with self.assertRaises(ValueError):
            make_engine("missing")
