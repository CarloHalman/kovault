"""Issue 30: grouptype / sourcetype are documented, a wrong key is called out, and a missing
required field gives a clear error instead of a raw NOT NULL one."""
import pathlib
import unittest

from kovault_mcp import blocks as bl
from tests import test_write_batch as twb

DOC = pathlib.Path(__file__).resolve().parents[3] / "plugin" / "templates" / "CLAUDE.md"


GROUP_NOT_NULL = 'null value in column "type" of relation "groups" violates not-null constraint'
SOURCE_NOT_NULL = 'null value in column "type" of relation "sources" violates not-null constraint'


class TestKeysAndErrors(twb.BatchCase):
    def run_write(self, blocks, fail_on=None, fail_msg=None):
        cur = twb.FakeCursor(fail_on)
        if fail_msg:
            real = cur.execute

            def execute(sql, params=None):
                try:
                    return real(sql, params)
                except RuntimeError:
                    raise RuntimeError(fail_msg)
            cur.execute = execute
        twb.sv._DB = twb.FakeDB(cur)
        return twb.sv.write(blocks), cur

    def test_wrong_group_key_warns_with_the_right_one(self):
        p = bl.parse_block("---\ntype: group\nname: G\ngroup_type: project\n---")
        self.assertTrue(any("group_type" in w and "grouptype" in w for w in p["warnings"]),
                        p["warnings"])

    def test_wrong_source_key_warns_with_the_right_one(self):
        p = bl.parse_block("---\ntype: source\nsource_type: website\nreference: r\n---")
        self.assertTrue(any("source_type" in w and "sourcetype" in w for w in p["warnings"]),
                        p["warnings"])

    def test_new_group_without_grouptype_gets_a_clear_error(self):
        out, cur = self.run_write(["---\ntype: group\nname: G\ngroup_type: project\n---"],
                                  fail_on="INSERT INTO groups", fail_msg=GROUP_NOT_NULL)
        self.assertIn("(error: block 0 (group): a new group needs `grouptype:`", out)
        self.assertNotIn("NOT NULL", out)
        self.assertIn("did you mean 'grouptype'", out)          # the parser warning rides along

    def test_new_source_without_sourcetype_gets_a_clear_error(self):
        out, cur = self.run_write(["---\ntype: source\ntitle: S\nreference: r\nsource_type: website\n---"],
                                  fail_on="INSERT INTO sources", fail_msg=SOURCE_NOT_NULL)
        self.assertIn("(error: block 0 (source): a new source needs `sourcetype:`", out)
        self.assertNotIn("NOT NULL", out)
        self.assertIn("did you mean 'sourcetype'", out)


class TestDocs(unittest.TestCase):
    def test_field_table_names_the_keys(self):
        text = DOC.read_text()
        self.assertIn("`grouptype:`", text)
        self.assertIn("`sourcetype:`", text)
        self.assertNotIn("group type `project|topic|area`, group `status`", text)   # keyless text gone
