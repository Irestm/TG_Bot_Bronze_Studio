from __future__ import annotations

import aiohttp
import pytest

from bot.adapters.nabve_client import NabveClient, NabveClientError


class _FakeResponse:
    def __init__(self, status: int, payload: dict) -> None:
        self.status = status
        self._payload = payload

    async def json(self, content_type=None):
        return self._payload


class _FakeRequestCtx:
    def __init__(self, response: _FakeResponse) -> None:
        self._response = response

    async def __aenter__(self) -> _FakeResponse:
        return self._response

    async def __aexit__(self, *args: object) -> None:
        return None


class _FakeSession:
    def __init__(self, responses: list[tuple[int, dict]], calls: list[dict], **kwargs: object) -> None:
        self._responses = responses
        self._calls = calls

    async def __aenter__(self) -> "_FakeSession":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    def request(self, method: str, url: str, json: dict | None = None) -> _FakeRequestCtx:
        self._calls.append({"method": method, "url": url, "json": json})
        status, payload = self._responses.pop(0)
        return _FakeRequestCtx(_FakeResponse(status, payload))


def _install_fake_aiohttp(monkeypatch, responses: list[tuple[int, dict]]) -> list[dict]:
    calls: list[dict] = []

    class _Session(_FakeSession):
        def __init__(self, **kwargs: object) -> None:
            super().__init__(responses, calls, **kwargs)

    monkeypatch.setattr(aiohttp, "ClientSession", _Session)
    return calls


async def test_get_status_parses_response(monkeypatch) -> None:
    calls = _install_fake_aiohttp(monkeypatch, [(200, {"state": "idle", "detail": ""})])
    client = NabveClient("http://100.1.1.1:8756", "secret-token")

    status = await client.get_status()

    assert status.state == "idle"
    assert calls[0]["method"] == "GET"
    assert calls[0]["url"] == "http://100.1.1.1:8756/api/status"


async def test_base_url_trailing_slash_is_stripped(monkeypatch) -> None:
    calls = _install_fake_aiohttp(monkeypatch, [(200, {"state": "idle"})])
    client = NabveClient("http://100.1.1.1:8756/", "token")

    await client.get_status()

    assert calls[0]["url"] == "http://100.1.1.1:8756/api/status"


async def test_ask_sends_text_and_language(monkeypatch) -> None:
    calls = _install_fake_aiohttp(
        monkeypatch, [(200, {"reply_text": "Сейчас 12:00", "status": "executed", "token": None})]
    )
    client = NabveClient("http://x", "token")

    reply = await client.ask("который час")

    assert reply.text == "Сейчас 12:00"
    assert calls[0]["json"] == {"text": "который час", "language": "ru"}


async def test_ask_surfaces_confirmation_required(monkeypatch) -> None:
    _install_fake_aiohttp(
        monkeypatch,
        [(200, {"reply_text": "Требуется подтверждение", "status": "confirmation_required", "token": "abc123"})],
    )
    client = NabveClient("http://x", "token")

    reply = await client.ask("выключи компьютер")

    assert reply.status == "confirmation_required"
    assert reply.token == "abc123"


async def test_non_200_raises_nabve_client_error_with_detail(monkeypatch) -> None:
    _install_fake_aiohttp(monkeypatch, [(401, {"detail": "Missing or invalid API token."})])
    client = NabveClient("http://x", "wrong-token")

    with pytest.raises(NabveClientError, match="Missing or invalid API token"):
        await client.get_status()


async def test_connection_error_raises_nabve_client_error(monkeypatch) -> None:
    class _RaisingSession:
        def __init__(self, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> "_RaisingSession":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        def request(self, *args: object, **kwargs: object):
            raise aiohttp.ClientConnectionError("refused")

    monkeypatch.setattr(aiohttp, "ClientSession", _RaisingSession)
    client = NabveClient("http://unreachable", "token")

    with pytest.raises(NabveClientError, match="Could not reach NABVE1"):
        await client.get_status()


async def test_list_plugin_suggestions_parses_result(monkeypatch) -> None:
    _install_fake_aiohttp(
        monkeypatch,
        [
            (
                200,
                {
                    "status": "executed",
                    "command": "plugin_agent_list_suggestions",
                    "message": "",
                    "token": None,
                    "result": {
                        "suggestions": [
                            {
                                "id": 1,
                                "description": "d",
                                "message": "m",
                                "status": "pending_review",
                                "plugin_name": "plugin_x",
                                "safety_flags": [],
                                "requires_manual_review": False,
                            }
                        ]
                    },
                },
            )
        ],
    )
    client = NabveClient("http://x", "token")

    suggestions = await client.list_plugin_suggestions()

    assert len(suggestions) == 1
    assert suggestions[0].id == 1
    assert suggestions[0].plugin_name == "plugin_x"
    assert suggestions[0].requires_manual_review is False


async def test_approve_plugin_returns_enabled_command(monkeypatch) -> None:
    _install_fake_aiohttp(
        monkeypatch,
        [
            (
                200,
                {
                    "status": "executed",
                    "command": "plugin_agent_approve",
                    "message": "",
                    "token": None,
                    "result": {"suggestion_id": 1, "enabled_command": "plugin_x"},
                },
            )
        ],
    )
    client = NabveClient("http://x", "token")

    enabled = await client.approve_plugin(1)

    assert enabled == "plugin_x"


async def test_reject_plugin_calls_the_right_command(monkeypatch) -> None:
    calls = _install_fake_aiohttp(
        monkeypatch,
        [(200, {"status": "executed", "command": "plugin_agent_reject", "message": "", "token": None, "result": {}})],
    )
    client = NabveClient("http://x", "token")

    await client.reject_plugin(7)

    assert calls[0]["json"] == {"command": "plugin_agent_reject", "params": {"suggestion_id": 7}}


async def test_requests_carry_the_token_header(monkeypatch) -> None:
    captured_headers: list[dict] = []

    class _Session(_FakeSession):
        def __init__(self, **kwargs: object) -> None:
            captured_headers.append(kwargs.get("headers", {}))
            super().__init__([(200, {"state": "idle"})], [], **kwargs)

    monkeypatch.setattr(aiohttp, "ClientSession", _Session)
    client = NabveClient("http://x", "my-secret-token")

    await client.get_status()

    assert captured_headers[0] == {"X-Assistant-Token": "my-secret-token"}
