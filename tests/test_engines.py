import unittest
from unittest.mock import Mock, patch

from face_capture.engines import ClassicEngine, DeepEngine
from face_capture.session import CaptureError


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.frame = Mock(ndim=3, shape=(100, 100, 3))
        self.cv2 = Mock()
        self.cv2.data.haarcascades = '/synthetic/'
        self.deep = Mock()

    def test_deep_rejects_zero_or_multiple_faces(self):
        with patch.dict("sys.modules", {"cv2": self.cv2, "face_recognition": self.deep}):
            for locations in ([], [(1, 2, 3, 4)] * 2):
                self.deep.face_locations.return_value = locations
                with self.subTest(locations=locations), self.assertRaises(CaptureError):
                    DeepEngine().sample(self.frame)
            self.deep.face_encodings.assert_not_called()

    def test_deep_requires_one_encoding(self):
        self.deep.face_locations.return_value = [(1, 2, 3, 4)]
        self.deep.face_encodings.return_value = []
        with patch.dict("sys.modules", {"cv2": self.cv2, "face_recognition": self.deep}):
            with self.assertRaises(CaptureError):
                DeepEngine().sample(self.frame)

    def test_classic_rejects_invalid_boxes(self):
        detector = self.cv2.CascadeClassifier.return_value
        detector.empty.return_value = False
        self.cv2.cvtColor.return_value = Mock(shape=(100, 100))
        with patch.dict("sys.modules", {"cv2": self.cv2}):
            for boxes in ([], [(0, 0, 2, 2)] * 2, [(0, 0, 0, 5)], [(90, 90, 20, 20)]):
                detector.detectMultiScale.return_value = boxes
                with self.subTest(boxes=boxes), self.assertRaises(CaptureError):
                    ClassicEngine().sample(self.frame)
            self.cv2.resize.assert_not_called()

    def test_bad_frame_rejected(self):
        with patch.dict("sys.modules", {"cv2": self.cv2, "face_recognition": self.deep}):
            with self.assertRaises(CaptureError):
                DeepEngine().sample(None)
            with self.assertRaises(CaptureError):
                ClassicEngine().sample(Mock(ndim=3, shape=(0, 0, 3)))
