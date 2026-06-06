"""Unit tests for src/hmi/main.py (streamlit + httpx mocked)."""

import httpx
from src.hmi import main as hmi_main


def _stub_streamlit(monkeypatch, calls: dict[str, object], *, button: bool) -> None:
    monkeypatch.setattr(hmi_main.st, "set_page_config", lambda **_: None)
    monkeypatch.setattr(hmi_main.st, "title", lambda *_: None)
    monkeypatch.setattr(hmi_main.st, "subheader", lambda *_: None)
    monkeypatch.setattr(hmi_main.st, "button", lambda *_: button)
    monkeypatch.setattr(hmi_main.st, "success", lambda *a: calls.__setitem__("success", a))
    monkeypatch.setattr(hmi_main.st, "error", lambda *a: calls.__setitem__("error", a))


def test_main_is_callable() -> None:
    assert callable(hmi_main.main)


def test_main_shows_health_on_success(monkeypatch) -> None:
    calls: dict[str, object] = {}
    _stub_streamlit(monkeypatch, calls, button=True)

    class _Resp:
        def raise_for_status(self) -> None: ...
        def json(self) -> dict[str, str]:
            return {"status": "ok"}

    monkeypatch.setattr(hmi_main.httpx, "get", lambda *_, **__: _Resp())
    hmi_main.main()
    assert "success" in calls and "error" not in calls


def test_main_shows_error_when_api_unreachable(monkeypatch) -> None:
    calls: dict[str, object] = {}
    _stub_streamlit(monkeypatch, calls, button=True)

    def _boom(*_, **__):
        raise httpx.ConnectError("unreachable")

    monkeypatch.setattr(hmi_main.httpx, "get", _boom)
    hmi_main.main()
    assert "error" in calls and "success" not in calls
