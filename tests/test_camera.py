import unittest
from unittest.mock import Mock

from face_capture.camera import Camera, CameraError


class CameraTests(unittest.TestCase):
    def setUp(self):
        self.device = Mock()
        self.device.isOpened.return_value = True
        self.factory = Mock(return_value=self.device)
        self.camera = Camera(2, self.factory)

    def test_open_and_close_idempotent(self):
        self.camera.open()
        self.camera.open()
        self.factory.assert_called_once_with(2)
        self.camera.close()
        self.camera.close()
        self.device.release.assert_called_once()
        self.assertFalse(self.camera.opened)

    def test_unavailable_camera_is_released(self):
        self.device.isOpened.return_value = False
        with self.assertRaises(CameraError):
            self.camera.open()
        self.device.release.assert_called_once()
        self.assertFalse(self.camera.opened)

    def test_read_failure_closes_device(self):
        self.device.read.return_value = (False, None)
        self.camera.open()
        with self.assertRaises(CameraError):
            self.camera.read()
        self.device.release.assert_called_once()
        self.assertFalse(self.camera.opened)

    def test_empty_frame_closes_device(self):
        self.device.read.return_value = (True, Mock(size=0))
        self.camera.open()
        with self.assertRaises(CameraError):
            self.camera.read()
        self.device.release.assert_called_once()

    def test_context_manager_closes_on_exception(self):
        with self.assertRaises(RuntimeError):
            with self.camera:
                raise RuntimeError("interrupção")
        self.device.release.assert_called_once()

    def test_valid_frame(self):
        frame = Mock(size=100)
        self.device.read.return_value = (True, frame)
        with self.camera:
            self.assertIs(self.camera.read(), frame)

    def test_read_without_opening(self):
        with self.assertRaises(CameraError):
            self.camera.read()
