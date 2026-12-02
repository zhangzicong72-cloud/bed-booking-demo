# 共享资源预约 Demo

移动端优先的**资源预约**最小实现：房间 / 床位 / 工位按时段占用，冲突与「整理间隔」由服务端判定，
界面只负责把结果说清楚。

<p align="center">
  <img src="docs/screenshots/01-mobile-list.png" width="260" alt="移动端列表">
  <img src="docs/screenshots/02-conflict.png" width="260" alt="冲突提示">
  <img src="docs/screenshots/04-desktop.png" width="520" alt="桌面端">
</p>

## 这个 demo 想说明什么

预约类工具真正难的不是日历控件，而是**冲突怎么判、判完怎么跟人说**。

| 常见做法 | 这里的问题 | 本 demo |
|---|---|---|
| 前端禁用已占用的格子 | 两个人同时提交，后端照样写进去 | 服务端在提交时再判一次，冲突返回 409 |
| 只回一句「预约失败」 | 用户不知道该改哪个时间 | 返回**原因 + 冲突方 + 最近可用时段** |
| 清洁/整理时间靠口头约定 | 上一场刚结束下一场就进去 | 冷却时间写进规则，可按时段配置 |
| 移动端把桌面表格缩小 | 一屏看不到三行 | 移动端优先布局，卡片化 + 底部面板 |

## 规则（`booking/rules.py`）

1. 半开区间 `[start, end)` 不允许重叠；
2. 一场结束后需要 `cooldown_min` 分钟整理时间，期间不能被占用（前后都算）；
3. 单次不超过 8 小时，结束必须晚于开始；
4. 冲突时 `suggest()` 按 15 分钟步进找最近的可用时段。

规则是**纯函数**，接口与测试共用同一份，页面上没有第二套 if。

## 快速开始

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m booking.wsgi          # http://127.0.0.1:8010
```

首次打开会自动写入 4 个房间（101 / 102 / 201 / 202）和几条当天示例占用，
方便直接看到冲突提示。关闭示例数据：`APP_DEMO_FILL=0`。

跑测试：

```bash
pytest -q      # 18 passed
```

## 目录

```
bed-booking-demo/
├─ booking/
│  ├─ rules.py     冲突与冷却判定（纯函数，无 IO）
│  ├─ store.py     SQLite 读写：rooms / bookings
│  ├─ views.py     页面 + 3 个 JSON 接口
│  ├─ config.py    环境变量配置
│  └─ wsgi.py      开发入口
├─ templates/index.html   单页，移动端优先
├─ static/                app.css / app.js（无框架、无构建）
├─ tests/                 18 个用例：规则 10 + 接口 8
└─ docs/screenshots/
```

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 预约页 |
| GET | `/api/board?day=YYYY-MM-DD` | 房间 + 当天占用 |
| POST | `/api/book` | `{room_id, day, start, end, owner}` |

成功 `201 {ok:true, id, board}`；冲突 `409 {ok:false, reason, detail, suggest}`。

```json
{
  "ok": false,
  "reason": "这个时间段已经被占用",
  "detail": "alice · 09:00–10:00",
  "suggest": { "start": "12:30", "end": "13:30" }
}
```

## 移动端细节

- 顶栏日期切换不刷新整页，只重取 `/api/board`；
- 底部面板（sheet）在小屏贴底、大屏居中，`env(safe-area-inset-bottom)` 适配刘海屏；
- 冲突提示里内嵌「改用 xx–xx」，点一下就把时间填好，不用手动改；
- `prefers-color-scheme` 无关，整体固定深色，减少户外强光下的白屏刺眼。

## 已知限制

- 未做并发锁：高并发下仍需数据库唯一约束或事务兜底（本项目示例层面用串行写 + 短超时）。
- 无用户体系，`owner` 是自由文本；真实系统应取登录态。
- 未做跨天预约与重复预约（每周固定），这两个在真实场景里很常见。
- 没有取消 / 改期接口。

## License

MIT
