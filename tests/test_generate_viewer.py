import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_viewer


class GenerateViewerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "simple_image_viewer.html"

    def fixture(self, relative_path):
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    def generate(self):
        with (
            patch.object(sys, "argv", ["generate_viewer.py", str(self.root)]),
            contextlib.redirect_stdout(io.StringIO()) as stdout,
        ):
            generate_viewer.main()
        return stdout.getvalue()

    def test_scan_orders_by_image_index_and_ignores_unrelated_entries(self):
        for name in (
            "images10/12.jpg",
            "images2/11.jpg",
            "images2/3.jpg",
            "images1/1.jpg",
            "images1/notes.jpg",
            "images1/200.png",
            "images8/99.jpg.bak",
            "archive/300.jpg",
            "images4",
            "100.jpg",
        ):
            self.fixture(name)
        (self.root / "images3").mkdir()

        self.assertEqual(
            generate_viewer.scan_images(self.root),
            [(1, 1, "images1"), (3, 11, "images2"), (12, 12, "images10")],
        )

    def test_regeneration_replaces_existing_viewer_and_updates_image_limits(self):
        self.fixture("images1/1.jpg")
        self.output.write_text("obsolete viewer", encoding="utf-8")
        self.generate()
        self.assertIn('id="image-number" min="1" max="1"', self.output.read_text(encoding="utf-8"))

        self.fixture("images1/2.jpg")
        self.fixture("images2/3.jpg")
        report = self.generate()
        html = self.output.read_text(encoding="utf-8")

        self.assertNotIn("obsolete viewer", html)
        self.assertIn('id="image-number" min="1" max="3"', html)
        self.assertIn("const totalImages = 3;", html)
        self.assertIn("if (imageIndex <= 2) return 'images1';", html)
        self.assertIn("if (imageIndex <= 3) return 'images2';", html)
        self.assertIn("images1、images2", html)
        self.assertIn("images1: 2 张", html)
        self.assertIn("images2: 1 张", html)
        self.assertIn("Total: 3", report)

    def test_no_images_leaves_existing_viewer_untouched(self):
        self.fixture("images1/readme.txt")
        self.output.write_text("existing viewer", encoding="utf-8")

        with self.assertRaises(SystemExit) as exit_info:
            self.generate()

        self.assertEqual(exit_info.exception.code, 0)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "existing viewer")
