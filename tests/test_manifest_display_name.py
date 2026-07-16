import ast
from pathlib import Path
import unittest


MANIFEST_PATH = Path(__file__).resolve().parents[1] / "__manifest__.py"


class TestManifestDisplayName(unittest.TestCase):
    def test_manifest_display_name(self):
        manifest = ast.literal_eval(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "AUTO-INFO : Currency Rate Bot")
