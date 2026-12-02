"""规则单测：这四条覆盖了真实使用里最常见的纠纷。"""
from booking import rules

DAY = "2026-03-02"


def test_overlap_helper():
    assert rules.overlap(10, 11, 10.5, 11.5) is True
    assert rules.overlap(10, 11, 11, 12) is False


def test_clean_booking_ok():
    ok, reason, _ = rules.check({"cooldown_min": 30}, DAY, "09:00", "10:00", [])
    assert ok, reason


def test_reject_overlap():
    busy = [(f"{DAY}T09:30:00", f"{DAY}T10:30:00", "alice")]
    ok, reason, detail = rules.check({"cooldown_min": 30}, DAY, "10:00", "11:00", busy)
    assert not ok and "占用" in reason
    assert "alice" in detail


def test_reject_within_cooldown():
    busy = [(f"{DAY}T09:00:00", f"{DAY}T10:00:00", "bob")]
    ok, reason, _ = rules.check({"cooldown_min": 30}, DAY, "10:15", "11:00", busy)
    assert not ok and "整理" in reason


def test_allow_after_cooldown():
    busy = [(f"{DAY}T09:00:00", f"{DAY}T10:00:00", "bob")]
    ok, reason, _ = rules.check({"cooldown_min": 30}, DAY, "10:30", "11:00", busy)
    assert ok, reason


def test_cooldown_before_existing():
    busy = [(f"{DAY}T11:00:00", f"{DAY}T12:00:00", "carol")]
    ok, reason, _ = rules.check({"cooldown_min": 30}, DAY, "10:40", "11:00", busy)
    assert not ok and "整理" in reason


def test_reject_reversed_time():
    ok, reason, _ = rules.check({}, DAY, "11:00", "10:00", [])
    assert not ok and "结束时间" in reason


def test_reject_too_long():
    ok, reason, _ = rules.check({}, DAY, "08:00", "20:00", [])
    assert not ok and "8 小时" in reason


def test_suggest_next_free_slot():
    busy = [(f"{DAY}T09:00:00", f"{DAY}T10:00:00", "bob")]
    s, e = rules.suggest({"cooldown_min": 30}, DAY, "09:30", "10:30", busy)
    assert s is not None and s >= "10:30"


def test_suggest_none_when_day_full():
    busy = [(f"{DAY}T00:00:00", f"{DAY}T23:59:00", "x")]
    s, e = rules.suggest({}, DAY, "10:00", "11:00", busy)
    assert s is None
