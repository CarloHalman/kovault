"""Issue 85: a `---` line inside a fenced code block in a body is body text, not a second template."""
import unittest

from kovault_mcp import blocks as bl

HID = "33333333-3333-3333-3333-333333333333"
SAMPLE = "---\ntype: task\ntitle: Ship it\n---"


class TestFencedTemplateInBody(unittest.TestCase):
    def test_backtick_fence_keeps_sample_in_body(self):
        text = f"---\ntype: header\nid: {HID}\n---\nExample:\n```\n{SAMPLE}\n```\nDone."
        p = bl.parse_block(text)
        self.assertIn(SAMPLE, p["fields"]["body"])
        self.assertTrue(p["fields"]["body"].endswith("Done."))

    def test_language_tag_and_tilde_fence(self):
        for opener, closer in (("```yaml", "```"), ("~~~", "~~~")):
            text = f"---\ntype: header\nid: {HID}\n---\n{opener}\n{SAMPLE}\n{closer}"
            self.assertIn(SAMPLE, bl.parse_block(text)["fields"]["body"])

    def test_template_after_the_fence_closes_is_still_refused(self):
        text = f"---\ntype: header\nid: {HID}\n---\n```\nx\n```\n{SAMPLE}"
        with self.assertRaises(bl.BlockError):
            bl.parse_block(text)

    def test_unfenced_concatenation_is_still_refused(self):
        text = f"---\ntype: header\nid: {HID}\n---\nbody\n{SAMPLE}"
        with self.assertRaises(bl.BlockError):
            bl.parse_block(text)
