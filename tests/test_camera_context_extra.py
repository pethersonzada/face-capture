import unittest
from unittest.mock import Mock
from face_capture.camera import Camera, CameraError


class CameraContextExtraTests(unittest.TestCase):
    def test_context_releases_after_exception(self):
        device = Mock()
        device.isOpened.return_value = True
        camera = Camera(factory=Mock(return_value=device))
        with self.assertRaisesRegex(RuntimeError, "test failure"):
            with camera as active:
                self.assertIs(active, camera)
                self.assertTrue(camera.opened)
                raise RuntimeError("test failure")
        self.assertFalse(camera.opened)
        device.release.assert_called_once_with()

    def test_read_closed_camera_fails(self):
        with self.assertRaises(CameraError):
            Camera().read()

    def test_negative_index_rejected(self):
        with self.assertRaises(ValueError):
            Camera(index=-1)
