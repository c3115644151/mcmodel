#!/usr/bin/env python3
"""Gate: the install plan is the documented order, and a bad spec fails at the door.

`install` is a facade over registry commands. Two things rot it: the order drifts away from the
pipeline (normalisers before the importer, gates before the thing they check), or a spec key is
silently ignored and the author believes a setting took effect. Both are cheap to assert here.
"""
from __future__ import annotations

import atexit
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
DEFAULTS = {"norm-icons": ["--apply"]}

from engine.model.install import SpecError, load_spec, plan

ROOT = TOOLS.parent


def spec_file(payload: dict) -> Path:
    """A spec on disk, removed when the test ends.

    delete=False used to be the whole story, and a relative temp directory (the sandbox leaves TEMP
    unset for some children) dropped those files into the checkout: six tmp*.json per run, committed
    by nobody and noticed by someone. The directory is cleaned up by the caller instead.
    """
    scratch = Path(__file__).resolve().parents[2] / "build" / "tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    directory = tempfile.mkdtemp(prefix="install-plan-", dir=scratch)
    atexit.register(shutil.rmtree, directory, True)
    path = Path(directory) / "spec.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class InstallPlanTests(unittest.TestCase):
    def test_order_puts_normalisers_after_the_importer(self):
        spec = load_spec(spec_file({"source": "s.bbmodel", "block_id": "probe"}))
        names = [name for name, _ in plan(spec, ROOT, DEFAULTS)]
        self.assertEqual(names[:4], ["uv-audit", "import-bbmodel", "norm-light", "norm-particles"])
        self.assertLess(names.index("norm-particles"), names.index("gate-light"))
        self.assertEqual(names[-1], "gate-portable")

    def test_icon_steps_only_exist_when_the_spec_asks_for_an_icon(self):
        without = [name for name, _ in plan(load_spec(spec_file({"source": "s.bbmodel", "block_id": "p"})), ROOT, DEFAULTS)]
        with_icon = [name for name, _ in plan(load_spec(spec_file({"source": "s.bbmodel", "block_id": "p", "icon": True})), ROOT, DEFAULTS)]
        self.assertNotIn("norm-icons", without)
        self.assertIn("norm-icons", with_icon)
        self.assertEqual(len(with_icon) - len(without), 2)  # norm-icons + its gate

    def test_plan_writes_into_the_detected_project(self):
        spec = load_spec(spec_file({"source": "s.bbmodel", "block_id": "probe"}))
        _, arguments = plan(spec, ROOT, DEFAULTS)[1]
        joined = " ".join(arguments).replace("\\", "/")
        self.assertNotIn("<mod_id>", joined)
        self.assertIn("src/main/resources/assets/", joined)

    def test_unknown_key_is_an_error_not_a_note(self):
        with self.assertRaises(SpecError) as caught:
            load_spec(spec_file({"source": "s.bbmodel", "block_id": "p", "iconn": True}))
        self.assertIn("iconn", str(caught.exception))

    def test_entry_point_builds_its_command_line(self):
        """The facade's CLI named TOOLS without defining it, so --help died with NameError.

        The entry is imported the way the launcher imports it — from its own directory, so the
        _entry bootstrap runs — and then asked for its parser, which is where the missing name
        used to blow up. A plan test cannot see this: the order was right and nothing ran.
        """
        deploy = str(TOOLS / "deploy")
        sys.path.insert(0, deploy)
        try:
            import install_piece
        finally:
            sys.path.remove(deploy)
        parsed = install_piece.parser().parse_args(["spec.json"])
        self.assertEqual(parsed.root, ROOT)

    def test_missing_key_names_what_is_missing(self):
        with self.assertRaises(SpecError) as caught:
            load_spec(spec_file({"source": "s.bbmodel"}))
        self.assertIn("block_id", str(caught.exception))


if __name__ == "__main__":
    unittest.main()