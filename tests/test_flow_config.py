import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flow.config import read_fight, read_profile, validate_environment

PROFILE = {
    "project_url": "https://flow.google.com/project/00000000-0000-0000-0000-000000000000",
    "account_email": "example@example.com",
    "reference_title": "Example reference",
}


class ConfigurationTests(unittest.TestCase):
    def test_independent_profile(self):
        self.assertEqual(read_profile(json.dumps(PROFILE)), PROFILE)

    def test_account_index_url(self):
        profile = dict(PROFILE, project_url=PROFILE["project_url"].replace("/project/", "/u/1/project/"))
        self.assertEqual(read_profile(json.dumps(profile)), profile)

    def test_missing_secret(self):
        with self.assertRaises(ValueError):
            read_profile("")

    def test_bad_profile(self):
        for changes in ({"project_url": "https://example.com/project/00000000-0000-0000-0000-000000000000"},
                        {"account_email": "invalid"}, {"reference_title": ""}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                read_profile(json.dumps(dict(PROFILE, **changes)))

    def test_default_fight(self):
        self.assertEqual(len(read_fight()["shots"]), 5)
        self.assertEqual(read_fight()["max_credits"], 60)

    def test_custom_fight(self):
        data = read_fight()
        data.update({"title": "New duel", "shots": ["Original action " + str(i) for i in range(5)], "max_credits": 50})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fight.json"
            path.write_text(json.dumps(data))
            with patch.dict(os.environ, {"FLOW_FIGHT_PROMPT": "Rooftop duel"}):
                result = read_fight(path)
            self.assertEqual(result["direction"], "Rooftop duel")
            self.assertEqual(result["max_credits"], 50)
            data["shots"] = data["shots"][:4]
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                read_fight(path)
            data["shots"] = ["Attack"] * 5
            data["max_credits"] = 110
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                read_fight(path)

    def test_environment_validation(self):
        with patch.dict(os.environ, {
            "FLOW_PROFILE": json.dumps(PROFILE),
            "BROWSERBASE_API_KEY": "synthetic-key",
            "BROWSERBASE_CONTEXT_ID": "synthetic-context",
        }, clear=True):
            self.assertEqual(validate_environment()[0], PROFILE)
        with patch.dict(os.environ, {"FLOW_PROFILE": json.dumps(PROFILE)}, clear=True):
            with self.assertRaises(ValueError):
                validate_environment()


if __name__ == "__main__":
    unittest.main()
