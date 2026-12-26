"""Verify experiment orchestration without opening Tk windows (also runs in CI)."""
import unittest

from bmp_lsb import BMP, BMPError
from robustness_gui import perform_experiment
from tests.test_robustness import smooth_image


class ExperimentTests(unittest.TestCase):
    def test_crop_preserves_or_removes_message_region(self):
        source = smooth_image(32, 32)
        payload = bytes(range(40))
        unchanged = source.data
        top = perform_experiment(source, payload, 'crop', rect=(0, 8, 32, 24))
        bottom = perform_experiment(source, payload, 'crop', rect=(0, 0, 32, 31))
        self.assertTrue(top['verdict']['exact'])
        self.assertFalse(bottom['verdict']['exact'])
        self.assertEqual(bottom['actual'][:28], payload[12:])
        self.assertEqual(source.data, unchanged)

    def test_capacity_loss_cannot_report_complete_recovery(self):
        source = smooth_image(32, 32)
        payload = bytes(range(100))
        result = perform_experiment(source, payload, 'crop', rect=(0, 31, 32, 1))
        self.assertEqual(result['actual'], payload[:12])
        self.assertEqual(result['verdict']['ber'], 0)
        self.assertFalse(result['verdict']['exact'])
        self.assertIsNone(result['visual'])

    def test_jpeg_returns_real_artifact_and_measures_damage(self):
        source = smooth_image(32, 32)
        payload = b'JPEG experiment payload' * 3
        result = perform_experiment(source, payload, 'jpeg', quality=90)
        self.assertTrue(result['jpeg'].startswith(b'\xff\xd8'))
        self.assertEqual(result['result'].width, source.width)
        self.assertEqual(result['carrier'].extract(len(payload)), payload)
        self.assertFalse(result['verdict']['exact'])
        self.assertGreater(result['visual']['mse'], 0)
        self.assertIsNone(result['layout'])


if __name__ == '__main__':
    unittest.main()
