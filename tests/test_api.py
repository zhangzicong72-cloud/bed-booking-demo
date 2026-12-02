"""接口行为：成功 201、冲突 409、参数错误 400、未知资源 404。"""
import json

DAY = "2026-03-02"


def book(client, room="r-101", start="09:00", end="10:00", owner="alice"):
    return client.post("/api/book", json={"room_id": room, "day": DAY,
                                          "start": start, "end": end, "owner": owner})


def test_board_has_rooms(client):
    data = client.get(f"/api/board?day={DAY}").get_json()
    assert len(data["rooms"]) == 4
    assert data["day"] == DAY


def test_book_ok(client):
    r = book(client)
    assert r.status_code == 201
    assert r.get_json()["ok"] is True


def test_book_conflict_returns_reason(client):
    book(client, start="09:00", end="10:00")
    r = book(client, start="09:30", end="10:30", owner="bob")
    assert r.status_code == 409
    body = r.get_json()
    assert body["ok"] is False and "占用" in body["reason"]
    assert body["suggest"] is not None


def test_book_cooldown(client):
    book(client, start="09:00", end="10:00")
    r = book(client, start="10:10", end="11:00", owner="bob")
    assert r.status_code == 409
    assert "整理" in r.get_json()["reason"]


def test_book_bad_payload(client):
    r = client.post("/api/book", json={"room_id": "r-101"})
    assert r.status_code == 400


def test_book_bad_day(client):
    r = client.post("/api/book", json={"room_id": "r-101", "day": "2026/03/02",
                                       "start": "09:00", "end": "10:00"})
    assert r.status_code == 400
    assert "YYYY-MM-DD" in r.get_json()["reason"]


def test_book_unknown_room(client):
    r = book(client, room="nope")
    assert r.status_code == 404


def test_index_renders(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "共享资源预约".encode() in r.data
