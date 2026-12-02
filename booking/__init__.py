"""共享资源预约 demo（以床位/房间为例）。

保留两个可展示的点：
1) 冲突与冷却规则集中在一个纯函数里，接口与测试共用；
2) 移动端优先的单页界面，点击即可预约，冲突时给出可读原因与替代时段。
"""
from flask import Flask

from .config import Config
from .views import views


def create_app(config_object=Config):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.from_object(config_object)
    app.register_blueprint(views)
    return app

__version__ = "0.1.0"
