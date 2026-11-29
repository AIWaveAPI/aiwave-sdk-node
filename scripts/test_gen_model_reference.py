"""The catalog source must be the full on-sale list, not a group-filtered rate card."""

import importlib.util
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location(
    "model_reference", Path(__file__).with_name("gen_model_reference.py")
)
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)

FIXTURE_CATALOG = """<!-- BEGIN AIWAVE MODEL CATALOG -->
## Model catalog (4 IDs on sale, read from live at build time)

- Directory: https://aiwave.live/models/
- Live rate card: https://aiwave.live/api/pricing
- 7 IDs from the 2026-10-24 snapshot are no longer on sale and are omitted: MiniMax-M2
- deepseek-v4-pro: https://aiwave.live/models/deepseek-v4-pro/ (groups: default, vip)
- qwen-audio-3.0-realtime-flash: no dedicated page yet (groups: default)
- nvidia/nemotron-3-super-120b-a12b:free: no dedicated page yet (groups: vip, svip, default)
- kling-v3: no dedicated page yet (groups: Visual Team, coding team)
<!-- END AIWAVE MODEL CATALOG -->
"""


class ModelReferenceTests(unittest.TestCase):
    def test_catalog_block_parses_only_group_annotated_entries(self):
        ids = generator.parse_catalog(FIXTURE_CATALOG, min_size=1)
        self.assertEqual(
            sorted(ids),
            [
                "deepseek-v4-pro",
                "kling-v3",
                "nvidia/nemotron-3-super-120b-a12b:free",
                "qwen-audio-3.0-realtime-flash",
            ],
        )

    def test_malformed_catalog_is_refused(self):
        with self.assertRaises(ValueError):
            generator.parse_catalog("no catalog block here", min_size=1)
        with self.assertRaises(ValueError):
            generator.parse_catalog(
                "<!-- BEGIN AIWAVE MODEL CATALOG -->\n<!-- END AIWAVE MODEL CATALOG -->",
                min_size=1,
            )
        # a truncated real catalog must be refused even below the default floor
        with self.assertRaises(ValueError):
            generator.parse_catalog(FIXTURE_CATALOG)

    def test_unknown_request_shapes_are_not_labeled_chat(self):
        model_ids = [
            "qwen-audio-3.0-realtime-flash",
            "qwen-image-3.0",
            "qwen3.7-text-embedding",
            "deepseek-v4-pro",
        ]
        reference = generator.render(model_ids)
        self.assertIn("Models on sale", reference)
        self.assertNotIn("chat / reasoning", reference)
        self.assertNotIn("| Kind |", reference)
        for model_id in model_ids:
            self.assertEqual(reference.count("`" + model_id + "`"), 1)
        self.assertIn("Request shape", reference)

    def test_group_filtered_rate_card_scope_is_documented(self):
        reference = generator.render(["deepseek-v4-pro"])
        self.assertIn("account-group filtered", reference)
        self.assertIn("all account groups", reference)


if __name__ == "__main__":
    unittest.main()
