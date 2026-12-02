"""配置：路径与时区开关都可由环境变量覆盖。"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-only")
    BOOKING_DB = Path(os.environ.get("APP_BOOKING_DB", BASE_DIR / "data" / "booking.db"))
    # 首次打开时自动填充几条示例占用，便于观察冲突提示
    DEMO_FILL = os.environ.get("APP_DEMO_FILL", "1") not in {"0", "false", "off"}
    TESTING = False
