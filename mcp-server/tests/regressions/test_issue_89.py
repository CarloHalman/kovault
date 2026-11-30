"""Issue 89: the group member query of an export is ordered, so two exports of the same data match."""
from kovault_mcp import export as ex

GID = "2f0c4a1e-1111-4222-8333-444455556666"


class CaptureDB:
    def __init__(self):
        self.member_sql = []

    def query(self, sql, params=None):
        if "FROM groups" in sql:
            return [{"id": GID, "name": "Infra", "type": "topic", "description": "d",
                     "participants": []}]
        if "group_links" in sql:
            self.member_sql.append(sql)
        return []

    def query_one(self, sql, params=None):
        return None


def test_member_query_orders_by_entity_id():
    db = CaptureDB()
    ex.build_bundle(db, ["groups"], None)
    assert len(db.member_sql) == 1
    assert db.member_sql[0].rstrip().endswith("ORDER BY e.id")
