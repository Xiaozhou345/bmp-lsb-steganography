import tempfile
import unittest
from pathlib import Path

from bmp_lsb import BMP
from carrier_metadata import read_length
from noise_attack import add_noise, experiment


SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class NoiseTests(unittest.TestCase):
    def test_formats_and_seeds(self):
        for name in ("gray256.bmp", "color256.bmp"):
            b = BMP.open(SAMPLES / name)
            self.assertEqual(add_noise(b, 0, 1, 42), (b, 0, 0))
            c, n, changed = add_noise(b, 1, 1, 42)
            self.assertEqual(n, b.sample_count)
            self.assertTrue(0 < changed < n)
            self.assertEqual(c.data[:b.offset], b.data[:b.offset])
            self.assertEqual(c.data[b.pixel_end:], b.data[b.pixel_end:])
            self.assertLessEqual(max(abs(c.value(i)-b.value(i)) for i in b.positions()), 1)
            self.assertTrue(c.data == add_noise(b, 1, 1, 42)[0].data)
            self.assertTrue(c.data != add_noise(b, 1, 1, 43)[0].data)

    def test_disk_and_metrics(self):
        b = BMP.open(SAMPLES / "4X4.bmp").embed(b"?S")
        with tempfile.TemporaryDirectory() as d:
            first = experiment(b, 2, 0, 1, 42, Path(d), "demo")
            second = experiment(b, 2, 1, 1, 42, Path(d), "demo")
            self.assertNotEqual(first["target"], second["target"])
            self.assertEqual(BMP.open(first["target"]), b)
            self.assertEqual(first["ber"], 0)
            self.assertEqual(second["before"], b"?S")
            self.assertEqual(second["ber"], second["changed"] / 16)
            self.assertEqual(read_length(second["target"], second["noisy"]), 2)

    def test_invalid_inputs(self):
        b = BMP.open(SAMPLES / "4X4.bmp")
        with tempfile.TemporaryDirectory() as d:
            for args in [(0, 1, 1, 42), (3, 1, 1, 42), (2, 1.1, 1, 42),
                         (2, -1, 1, 42), (2, 1, 0, 42), (2, 1, 256, 42),
                         (2, 1, 1, -1), (2, float("nan"), 1, 42)]:
                with self.assertRaises(ValueError):
                    experiment(b, *args, Path(d), "demo")
            self.assertFalse(list(Path(d).iterdir()))
