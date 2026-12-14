"""Path filtering distinguishes mathematical notation from filesystem roots."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from method_loop import cards


class CardPathPrivacy(unittest.TestCase):
    def test_mathematical_division_and_latex_are_not_paths(self):
        with TemporaryDirectory() as tmp:
            for text in (
                "log((1 - τ) / τ) and τ = 1/2; x / 0 = 0",
                r"\det A, \operatorname{tr} A, \mathbb{E} X",
                "‖M‖²/(1-α) and KL/relative entropy",
                "--model / --effort",
                "https:" + chr(47) * 2 + "example.invalid/reference",
            ):
                with self.subTest(text=text):
                    cards._public({"rule": text}, Path(tmp))

    def test_absolute_and_unc_paths_remain_rejected(self):
        sep = chr(47)
        backslash = chr(92)
        disk = chr(81) + chr(58)
        paths = [
            str(Path.cwd() / "sensitive"),
            disk + sep + "private" + sep + "material",
            disk + backslash + "private" + backslash + "material",
            sep + "private" + sep + "material",
            sep + "confidential",
            backslash * 2 + "server" + backslash + "share" + backslash + "material",
            sep * 2 + "server" + sep + "share" + sep + "material",
            backslash + "private" + backslash + "material",
        ]
        for path in paths:
            for value in (path, "source=" + path):
                with self.subTest(path=path):
                    with self.assertRaisesRegex(ValueError, "Private path or credential"):
                        cards._public({"rule": value})

    def test_credentials_still_fail_closed(self):
        for value in (
            "org-" + "x" * 18,
            "ghp_" + "x" * 24,
            "api_key" + ": " + "x" * 24,
            "Authorization" + ": Bearer " + "x" * 24,
        ):
            with self.subTest(kind=value[:4]):
                with self.assertRaisesRegex(ValueError, "Private path or credential"):
                    cards._public({"rule": value})

    def test_partial_failed_claim_remains_rejected(self):
        fragment = "synthetic withheld mathematical statement"
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "runs" / "sample"
            folder.mkdir(parents=True)
            (folder / "result.json").write_text(json.dumps({"claims": [
                {"status": "fail", "quote": "prefix " + fragment + " suffix"},
            ]}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Private claim overlap"):
                cards._public({"rule": fragment[3:27]}, root)


if __name__ == "__main__":
    unittest.main()
