import unittest
from unittest.mock import patch, MagicMock

from face_capture.cloud import API_URL, check_cloud


class CloudTests(unittest.TestCase):
    @patch.dict("os.environ", {"FACE_RECOGNITION_OFFLINE": "1"})
    @patch("face_capture.cloud.urlopen")
    def test_offline_never_contacts_network(self, open_url):
        self.assertFalse(check_cloud())
        open_url.assert_not_called()

    @patch.dict("os.environ", {"FACE_RECOGNITION_OFFLINE": "0"})
    @patch("face_capture.cloud.urlopen", side_effect=TimeoutError)
    def test_timeout_preserves_local_mode(self, _open):
        self.assertFalse(check_cloud())

    @patch.dict("os.environ", {"FACE_RECOGNITION_OFFLINE": "0"})
    @patch("face_capture.cloud.urlopen")
    def test_health(self, open_url):
        response = MagicMock()
        response.status = 200
        response.geturl.return_value = API_URL + "/health"
        response.read.return_value = b'{"status":"ok"}'
        open_url.return_value.__enter__.return_value = response
        self.assertTrue(check_cloud())
        self.assertIsNone(open_url.call_args.args[0].data)
