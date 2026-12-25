import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile
from audit import BASE
from version_floor import VERSIONS, summarize, inspect_wheel


class VersionFloorTest(unittest.TestCase):
    def test_complete_series_and_regression(self):
        rows = [{"version": v, "linked_static_fps_declared": i >= 10,
                 "direct_fps_declared": False} for i,v in enumerate(VERSIONS)]
        result = summarize(rows)
        self.assertEqual(result["examined"], 29)
        self.assertEqual(result["first_linked_static_fps"], "2.18.0")
        self.assertEqual(result["previous_examined"], "2.17.0")
        self.assertTrue(result["continuous_through_end"])
        rows[-2]["linked_static_fps_declared"] = False
        self.assertFalse(summarize(rows)["continuous_through_end"])
        with self.assertRaises(ValueError):
            summarize(rows[:-1])

    def test_requires_linked_declaration_not_just_same_field_name(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "fake.whl"
            for alias, expected in (("StaticMediaProcessingParam", True), ("OtherParam", False)):
                with ZipFile(path, "w") as z:
                    z.writestr("google_genai-2.18.0.dist-info/METADATA",
                               "Name: google-genai\nVersion: 2.18.0\n")
                    z.writestr(BASE + "videocontent.py",
                               "ProcessingParam = Union[MediaProcessingParam, Other]\n"
                               "class VideoContentParam:\n    processing: ProcessingParam\n")
                    z.writestr(BASE + "mediaprocessing.py", "MediaProcessingParam = " + alias)
                    z.writestr(BASE + "staticmediaprocessing.py",
                               "class StaticMediaProcessingParam:\n    fps: float\n")
                row = inspect_wheel(path, "2.18.0")
                self.assertEqual(row["linked_static_fps_declared"], expected)
                self.assertFalse(row["direct_fps_declared"])
                with self.assertRaises(ValueError):
                    inspect_wheel(path, "2.17.0")
