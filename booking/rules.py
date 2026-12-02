"""冲突判定：把「不能撞号」写成可以单测的纯函数。

真实项目里最容易出问题的地方，是把业务约束散落在页面的 if 里。
这里所有约束集中在 check()，页面、接口、脚本共用同一个判断。
"""
from datetime import datetime, timedelta

# 默认规则：同一资源不允许时间重叠；结束后需要一段冷却时间才能再次占用
DEFAULT_COOLDOWN_MIN = 30


def parse(day: str, hhmm: str) -> datetime:
    return datetime.strptime(f"{day} {hhmm}", "%Y-%m-%d %H:%M")


def overlap(a_start, a_end, b_start, b_end) -> bool:
    """半开区间相交：[a_start, a_end) 与 [b_start, b_end) 有交集。"""
    return a_start < b_end and b_start < a_end


def check(rules, day, start, end, existing):
    """返回 (ok, reason, detail)。

    existing: [(start_iso, end_iso, owner)] —— 该资源当天已有的占用
    """
    if not (start and end):
        return False, "请选择开始与结束时间", ""
    s, e = parse(day, start), parse(day, end)
    if e <= s:
        return False, "结束时间要晚于开始时间", ""
    if (e - s) > timedelta(hours=8):
        return False, "单次预约不能超过 8 小时", ""

    cooldown = timedelta(minutes=rules.get("cooldown_min", DEFAULT_COOLDOWN_MIN))
    for b_start_iso, b_end_iso, owner in existing:
        b_s = datetime.fromisoformat(b_start_iso)
        b_e = datetime.fromisoformat(b_end_iso)
        if overlap(s, e, b_s, b_e):
            return False, "这个时间段已经被占用", f"{owner} · {b_s:%H:%M}–{b_e:%H:%M}"
        # 冷却：紧邻之前或紧邻之后都不允许
        if b_e <= s < b_e + cooldown:
            return False, f"上一场结束后需要 {int(cooldown.total_seconds() // 60)} 分钟整理时间", \
                f"{owner} 到 {b_e:%H:%M} 结束"
        if e <= b_s < e + cooldown:
            return False, f"下一场的开始时间太近，需要 {int(cooldown.total_seconds() // 60)} 分钟整理时间", \
                f"{owner} 从 {b_s:%H:%M} 开始"
    return True, "", ""


def suggest(rules, day, start, end, existing):
    """冲突时给一个可用的最近时段，避免用户自己猜。"""
    cooldown = timedelta(minutes=rules.get("cooldown_min", DEFAULT_COOLDOWN_MIN))
    duration = parse(day, end) - parse(day, start)
    cursor = parse(day, start)
    limit = parse(day, "23:59")
    busy = sorted((datetime.fromisoformat(a), datetime.fromisoformat(b)) for a, b, _ in existing)
    while cursor + duration <= limit:
        cand_end = cursor + duration
        free = all(
            not overlap(cursor, cand_end, b_s - cooldown, b_e + cooldown) for b_s, b_e in busy
        )
        if free:
            return cursor.strftime("%H:%M"), cand_end.strftime("%H:%M")
        cursor += timedelta(minutes=15)
    return None, None
