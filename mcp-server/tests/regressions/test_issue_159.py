"""Issue 159: kovault-db needs more than Docker's default 64 MB of /dev/shm, or the HNSW index
build fails during a restore of a real sized vault."""
from pathlib import Path

import yaml

COMPOSE = Path(__file__).resolve().parents[3] / "docker" / "docker-compose.yml"


def test_kovault_db_has_enough_shared_memory():
    db = yaml.safe_load(COMPOSE.read_text())["services"]["kovault-db"]
    size = str(db["shm_size"]).lower()
    mb = int(size[:-2]) * 1024 if size.endswith("gb") else int(size[:-2]) if size.endswith("mb") else int(size) // 2**20
    assert mb >= 512
