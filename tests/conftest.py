"""pytest 夹具：每个测试用独立临时库。"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from booking import create_app          # noqa: E402
from booking.config import Config      # noqa: E402


@pytest.fixture()
def app(tmp_path):
    class TestConfig(Config):
        TESTING = True
        BOOKING_DB = tmp_path / "b.db"
        DEMO_FILL = False
        SECRET_KEY = "t"

    return create_app(TestConfig)


@pytest.fixture()
def client(app):
    return app.test_client()
