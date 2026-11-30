import unittest
from unittest.mock import Mock
from face_capture.camera import Camera, CameraError


class CameraLifecycleExtraTests(unittest.TestCase):
    def test_open_and_close_are_idempotent(self):
        device = Mock()
        device.isOpened.return_value = True
        factory = Mock(return_value=device)
        camera = Camera(factory=factory)
        camera.open()
        camera.open()
        factory.assert_called_once_with(0)
        camera.close()
        camera.close()
        device.release.assert_called_once_with()
        self.assertFalse(camera.opened)

    def test_failed_read_releases_device(self):
        device = Mock()
        device.isOpened.return_value = True
        device.read.return_value = (False, None)
        camera = Camera(factory=Mock(return_value=device))
        camera.open()
        with self.assertRaises(CameraError):
            camera.read()
        device.release.assert_called_once_with()
        self.assertFalse(camera.opened)

    def test_unavailable_device_is_released(self):
        device = Mock()
        device.isOpened.return_value = False
        camera = Camera(factory=Mock(return_value=device))
        with self.assertRaises(CameraError):
            camera.open()
        device.release.assert_called_once_with()
        self.assertFalse(camera.opened)
