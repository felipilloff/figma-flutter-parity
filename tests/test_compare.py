"""Exercise the public CLI with locally generated, independent PNG files."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "figma-flutter-parity" / "scripts" / "compare.py"


class CompareTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ref = self.root / "figma.png"
        self.actual = self.root / "flutter.png"
        self.frame = Image.new("RGBA", (130, 65), (12, 23, 34, 255))
        self.frame.save(self.ref)
        self.frame.save(self.actual)

    def compare(self, code, *, actual=None, size="130x65", folder="run"):
        output = self.root / folder
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.ref), str(actual or self.actual),
             "--size", size, "--out", str(output)],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return output

    def test_equivalent_rgb_and_rgba(self):
        self.frame.convert("RGB").save(self.actual, compress_level=1)
        output = self.compare(0)
        report = json.loads((output / "report.json").read_bytes())
        self.assertEqual(report["status"], "EXACT")
        self.assertEqual(report["changed"], 0)
        self.assertEqual(report["total"], 8450)
        self.assertIsNone(report["bounds_xyxy_exclusive"])

    def test_single_step_in_each_channel_at_last_pixel(self):
        for index, channel in enumerate("RGBA"):
            with self.subTest(channel=channel):
                frame = self.frame.copy()
                color = list(frame.getpixel((129, 64)))
                color[index] -= 1
                frame.putpixel((129, 64), tuple(color))
                frame.save(self.actual)
                output = self.compare(1, folder=channel)
                data = json.loads((output / "report.json").read_bytes())
                self.assertEqual(data["status"], "DIFFERENT")
                self.assertEqual(data["changed"], 1)
                self.assertEqual(data["max_channel_delta"], 1)
                self.assertEqual(data["bounds_xyxy_exclusive"], [129, 64, 130, 65])
                with Image.open(output / "diff.png") as diff:
                    self.assertEqual(diff.getpixel((129, 64)), (255, 0, 119))

    def test_multiple_channel_changes_count_once_per_pixel(self):
        self.frame.paste((0, 0, 0, 0), (62, 0, 65, 3))
        self.frame.save(self.actual)
        data = json.loads((self.compare(1) / "report.json").read_bytes())
        self.assertEqual(data["changed"], 9)
        self.assertEqual([t["changed"] for t in data["top_64px_tiles"]], [6, 3])
        self.assertAlmostEqual(data["changed_percent"], 900 / 8450)

    def test_wrong_export_scale(self):
        out = self.compare(2, size="260x130")
        self.assertFalse((out / "diff.png").exists())
        self.assertEqual(json.loads((out / "report.json").read_bytes())["status"],
                         "SIZE_MISMATCH")

    def test_mismatched_images(self):
        self.frame.crop((0, 0, 129, 65)).save(self.actual)
        out = self.compare(2)
        self.assertFalse((out / "diff.png").exists())
        self.assertNotIn("changed_percent", json.loads((out / "report.json").read_bytes()))

    def test_reject_same_file(self):
        self.assertFalse(self.compare(2, actual=self.ref).exists())

    def test_reject_invalid_png(self):
        self.actual.write_bytes(b"invalid png")
        self.assertFalse(self.compare(2).exists())

    def test_reject_16_bit(self):
        Image.new("I;16", (130, 65)).save(self.actual)
        self.assertFalse(self.compare(2).exists())

    def test_keep_previous_output(self):
        out = self.compare(0)
        report = (out / "report.json").read_bytes()
        self.frame.paste((0, 0, 0, 0), (0, 0, 4, 3))
        self.frame.save(self.actual)
        self.compare(2)
        self.assertEqual((out / "report.json").read_bytes(), report)


if __name__ == "__main__":
    unittest.main()
