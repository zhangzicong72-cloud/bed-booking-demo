"""路由：一个页面 + 三个 JSON 接口。校验全部在服务端做一次。"""
from datetime import date, datetime, timedelta

from flask import Blueprint, current_app, jsonify, render_template, request

from . import rules, store

views = Blueprint("views", __name__)


def _today():
    return request.args.get("day") or date.today().isoformat()


def _conn():
    return store.connect(current_app.config["BOOKING_DB"])


@views.route("/")
def index():
    conn = _conn()
    store.seed(conn)
    day = _today()
    if current_app.config.get("DEMO_FILL"):
        store.demo_fill(conn, day)
    board = store.day_board(conn, day)
    conn.close()
    return render_template("index.html", board=board, today=date.today().isoformat())


@views.route("/api/board")
def api_board():
    conn = _conn()
    store.seed(conn)
    data = store.day_board(conn, _today())
    data["stats"] = store.stats(conn, _today())
    conn.close()
    return jsonify(data)


@views.route("/api/book", methods=["POST"])
def api_book():
    """成功返回 201；冲突返回 409 + 可读原因 + 最近可用时段建议。"""
    payload = request.get_json(silent=True) or {}
    room_id = (payload.get("room_id") or "").strip()
    day = (payload.get("day") or "").strip()
    start = (payload.get("start") or "").strip()
    end = (payload.get("end") or "").strip()
    owner = (payload.get("owner") or "").strip() or "匿名"

    if not (room_id and day and start and end):
        return jsonify({"ok": False, "reason": "参数不完整", "detail": "需要 room_id / day / start / end"}), 400
    try:
        datetime.strptime(day, "%Y-%m-%d")
    except ValueError:
        return jsonify({"ok": False, "reason": "日期格式应为 YYYY-MM-DD", "detail": day}), 400

    conn = _conn()
    store.seed(conn)
    rm = store.room(conn, room_id)
    if not rm:
        conn.close()
        return jsonify({"ok": False, "reason": "资源不存在"}), 404

    existing = store.busy(conn, room_id, day)
    ok, reason, detail = rules.check(rm, day, start, end, existing)
    if not ok:
        s2, e2 = rules.suggest(rm, day, start, end, existing)
        conn.close()
        return jsonify({
            "ok": False,
            "reason": reason,
            "detail": detail,
            "suggest": {"start": s2, "end": e2} if s2 else None,
        }), 409

    start_iso = f"{day}T{start}:00"
    end_iso = f"{day}T{end}:00"
    new_id = store.create(conn, room_id, day, start_iso, end_iso, owner, payload.get("note", ""))
    board = store.day_board(conn, day)
    conn.close()
    return jsonify({"ok": True, "id": new_id, "board": board}), 201
