import struct
import unittest
from pathlib import Path


class BrandTests(unittest.TestCase):
    def test_brand_assets(self):
        assets = Path(__file__).resolve().parents[1] / "face_capture" / "assets"
        self.assertIn("Face Recognition", (assets / "brand.svg").read_text(encoding="utf-8"))
        png = (assets / "brand.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack_from(">II", png, 16), (64, 64))
        ico = (assets / "brand.ico").read_bytes()
        self.assertEqual(struct.unpack_from("<HHH", ico), (0, 1, 4))
        sizes = {(ico[6+i*16] or 256, ico[7+i*16] or 256) for i in range(4)}
        self.assertEqual(sizes, {(256,256),(64,64),(32,32),(16,16)})
