import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fetch_images.sh"

# Export a shell function so the real script never contacts the image service.
MOCK_DOWNLOAD = r"""
curl() {
    local dest
    while (( $# )); do
        if [[ "$1" == -o ]]; then dest="$2"; shift; fi
        shift
    done
    printf '.\n' >> "$CALL_LOG"
    if [[ "$DOWNLOAD_MODE" == fail ]]; then return 28; fi
    # JPEG/JFIF signature plus unique bytes for the script's file and hash checks.
    printf '\377\330\377\340\000\020JFIF\000\001\001\000\000\001\000\001\000\000%s\377\331' \
        "$(wc -l < "$CALL_LOG")" > "$dest"
}
export -f curl
exec bash "$@"
"""


class FetchImagesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "scripts").mkdir()
        self.script = self.root / "scripts" / SCRIPT.name
        shutil.copyfile(SCRIPT, self.script)
        self.calls = self.root / "calls"
        self.hashes = self.root / ".image_hashes" / "hashes.md5"

    def fetch(self, *args, mode="success"):
        result = subprocess.run(
            ["bash", "-c", MOCK_DOWNLOAD, "test-fetch", str(self.script), *args],
            env={**os.environ, "CALL_LOG": str(self.calls), "DOWNLOAD_MODE": mode},
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_default_batch_stops_after_ten_successes(self):
        self.fetch()

        self.assertEqual(len(self.calls.read_text().splitlines()), 10)
        self.assertEqual(
            {path.name for path in (self.root / "images1").iterdir()},
            {f"{index}.jpg" for index in range(1, 11)},
        )
        self.assertEqual(len(self.hashes.read_text().splitlines()), 10)

    def test_default_attempt_limit_stops_when_downloads_keep_failing(self):
        self.fetch(mode="fail")

        self.assertEqual(len(self.calls.read_text().splitlines()), 60)
        self.assertEqual(list(self.root.glob("images*")), [])
        self.assertEqual(self.hashes.read_text(), "")

    def test_rollover_replaces_file_blocking_next_image_directory(self):
        previous = self.root / "images1" / "749.jpg"
        previous.parent.mkdir()
        previous.write_bytes(b"existing image")
        blocked = self.root / "images2"
        blocked.write_text("nonempty stray file")

        self.fetch("2", "2")

        self.assertEqual(previous.read_bytes(), b"existing image")
        self.assertTrue((previous.parent / "750.jpg").is_file())
        self.assertTrue((blocked / "751.jpg").is_file())
        self.assertEqual(
            [line.split()[1] for line in self.hashes.read_text().splitlines()],
            ["750.jpg", "751.jpg"],
        )
