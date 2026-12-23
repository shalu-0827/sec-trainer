import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import backend.database as database  # noqa: E402


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """把数据库指向临时文件，避免测试污染真实 data.db。"""
    db_file = tmp_path / "test.db"
    monkeypatch.setattr(database, "DB_PATH", db_file)
    database.init_db()
    return db_file


@pytest.fixture
def raw_client(temp_db):
    """未登录的测试客户端，用于验证鉴权拦截。"""
    from fastapi.testclient import TestClient

    from backend.app import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client(temp_db):
    """已登录（学员 tester）的测试客户端，覆盖绝大多数接口。"""
    from fastapi.testclient import TestClient

    from backend.app import app

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/auth/register",
            json={"username": "tester", "password": "tester123"},
        )
        token = response.json()["token"]
        test_client.headers.update({"Authorization": f"Bearer {token}"})
        yield test_client


@pytest.fixture
def admin_client(temp_db):
    """已登录（默认管理员 admin/admin123）的测试客户端。"""
    from fastapi.testclient import TestClient

    from backend.app import app

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
        token = response.json()["token"]
        test_client.headers.update({"Authorization": f"Bearer {token}"})
        yield test_client
