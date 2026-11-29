"""Integração opcional com bibliotecas reais e dados inteiramente artificiais."""
import unittest

try:
    import cv2
    import numpy as np
    NATIVE = hasattr(cv2, "face")
except ImportError:
    NATIVE = False

from face_capture.engines import ClassicEngine
from face_capture.session import CaptureError


@unittest.skipUnless(NATIVE, "Instale as dependências clássicas para este teste")
class NativeTests(unittest.TestCase):
    def test_blank_frame_is_rejected(self):
        with self.assertRaises(CaptureError):
            ClassicEngine().sample(np.zeros((200, 200, 3), dtype=np.uint8))

    def test_lbph_can_compare_artificial_matrices(self):
        rng = np.random.default_rng(42)
        sample = rng.integers(0, 256, (200, 200), dtype=np.uint8)
        distance = ClassicEngine().distance(sample, sample.copy())
        self.assertAlmostEqual(distance, 0.0, places=5)
