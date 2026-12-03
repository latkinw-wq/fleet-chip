"""Контракт инструмента ``fleet_status``: хендлер обязан вернуть ТЕКСТ.

Регрессия 0.3.0: ``handle_tool`` возвращал dict, и ядро Hermes отбивало вызов
("unsupported result type: dict") — инструмент не работал ни у кого, хотя
``/fleet`` и чип (REST) жили своей жизнью. Тест держит контракт без запуска
гейтвея.

Модуль плагина лежит в каталоге с дефисом (``fleet-chip``), поэтому грузим его
через пакет-обёртку, как это делает сам Hermes: ``from . import fleet_data``
внутри ``register()`` требует пакетного контекста.
"""

import importlib.util
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class _StubCtx:
    """Минимальный ctx: запоминает регистрации и отдаёт дефолты конфига."""

    def __init__(self):
        self.tool = None
        self.command = None

    def register_tool(self, **kwargs):
        self.tool = kwargs

    def register_command(self, name, handler, description=""):
        self.command = (name, handler)

    def get_config(self, key, default=None):
        return default


def _load_plugin_module():
    package = types.ModuleType("fleet_plug")
    package.__path__ = [str(ROOT)]
    sys.modules["fleet_plug"] = package
    spec = importlib.util.spec_from_file_location("fleet_plug", ROOT / "__init__.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["fleet_plug"] = module
    spec.loader.exec_module(module)
    return module


def test_register_exposes_tool_and_command():
    ctx = _StubCtx()
    _load_plugin_module().register(ctx)

    assert ctx.tool is not None, "register() must register the fleet_status tool"
    assert ctx.tool["name"] == "fleet_status"
    assert callable(ctx.tool["handler"])
    assert ctx.command is not None and ctx.command[0] == "fleet"


def test_tool_handler_returns_json_text():
    """dict от хендлера = сломанный инструмент; контракт — строка."""
    ctx = _StubCtx()
    _load_plugin_module().register(ctx)

    out = ctx.tool["handler"]({})

    assert isinstance(out, str), f"handler must return str, got {type(out).__name__}"
    snapshot = json.loads(out)
    assert "chip" in snapshot and "rows" in snapshot


def test_slash_handler_returns_text():
    ctx = _StubCtx()
    _load_plugin_module().register(ctx)

    out = ctx.command[1]("")

    assert isinstance(out, str) and out.strip()
