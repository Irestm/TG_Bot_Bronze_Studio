from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import aiohttp

_REQUEST_TIMEOUT_SECONDS = 20.0
_TOKEN_HEADER = "X-Assistant-Token"


class NabveClientError(RuntimeError):
    """Raised on anything that isn't a clean 200 from NABVE1 — a wrong/
    stale NABVE_API_TOKEN, the assistant machine being unreachable over
    Tailscale, or an unknown command name. Handlers in
    entrypoints/telegram/nabve.py catch this and show the admin a short
    error instead of letting aiohttp's own exception surface raw."""


@dataclass(frozen=True)
class NabveStatus:
    state: str
    detail: str = ""


@dataclass(frozen=True)
class NabveReply:
    """Unified shape for both /api/voice/text_query (its own `reply_text`)
    and /api/command /api/command/confirm (their `message`) — the bot only
    ever needs "what text do I show the admin," not which NABVE1 endpoint
    it came from."""

    text: str
    status: str | None = None
    token: str | None = None


@dataclass(frozen=True)
class PluginSuggestion:
    id: int
    description: str
    message: str
    status: str
    plugin_name: str | None = None
    safety_flags: list[str] = field(default_factory=list)
    requires_manual_review: bool = False


class NabveClient:
    """Thin adapter over a personal NABVE1 assistant instance's local HTTP
    API (see that repo's core/main.py) — reached here over Tailscale, never
    a public endpoint. Every request carries the shared assistant API token
    the same way NABVE1's own desktop frontend does (X-Assistant-Token
    header) — one token for everything, no per-route scoping on that side
    either, so this client doesn't need one.

    Uses aiohttp (already a transitive dependency of aiogram — no new
    package needed) rather than adding a second HTTP client library."""

    def __init__(self, base_url: str, api_token: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._headers = {_TOKEN_HEADER: api_token}

    async def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        timeout = aiohttp.ClientTimeout(total=_REQUEST_TIMEOUT_SECONDS)
        try:
            async with aiohttp.ClientSession(headers=self._headers, timeout=timeout) as session:
                async with session.request(method, f"{self._base_url}{path}", json=json) as response:
                    body = await response.json(content_type=None)
                    if response.status != 200:
                        detail = body.get("detail") if isinstance(body, dict) else None
                        raise NabveClientError(detail or f"NABVE1 {method} {path} failed: HTTP {response.status}")
                    return body
        except aiohttp.ClientError as exc:
            raise NabveClientError(f"Could not reach NABVE1 at {self._base_url}: {exc}") from exc

    async def get_status(self) -> NabveStatus:
        data = await self._request("GET", "/api/status")
        return NabveStatus(state=data["state"], detail=data.get("detail", ""))

    async def ask(self, text: str, language: str = "ru") -> NabveReply:
        """Keyboard-style free-text query — the same interpret -> ai_router
        -> dispatch pipeline NABVE1's own desktop UI uses (see that repo's
        core/voice/web_pipeline.py::process_text_query), including its
        run_task_plan multi-step command. Returns status="confirmation_required"
        with a token when the resolved command is dangerous=True (e.g.
        "выключи компьютер") — see confirm() below."""
        data = await self._request("POST", "/api/voice/text_query", {"text": text, "language": language})
        return NabveReply(text=data["reply_text"], status=data.get("status"), token=data.get("token"))

    async def confirm(self, token: str, approved: bool) -> NabveReply:
        data = await self._request("POST", "/api/command/confirm", {"token": token, "approved": approved})
        return NabveReply(text=data.get("message", ""), status=data.get("status"), token=data.get("token"))

    async def _run_command(self, command: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        data = await self._request("POST", "/api/command", {"command": command, "params": params or {}})
        return data.get("result") or {}

    async def list_plugin_suggestions(self) -> list[PluginSuggestion]:
        """PENDING_REVIEW/REQUIRES_REVIEW candidates from NABVE1's
        modules/plugin_agent — code an AI already generated for a repeated
        voice question, waiting on a human approve/reject (see
        approve_plugin/reject_plugin below)."""
        result = await self._run_command("plugin_agent_list_suggestions")
        return [
            PluginSuggestion(
                id=item["id"],
                description=item.get("description", ""),
                message=item.get("message", ""),
                status=item.get("status", ""),
                plugin_name=item.get("plugin_name"),
                safety_flags=list(item.get("safety_flags") or []),
                requires_manual_review=bool(item.get("requires_manual_review")),
            )
            for item in result.get("suggestions", [])
        ]

    async def get_plugin_code(self, suggestion_id: int) -> str:
        result = await self._run_command("plugin_agent_get_code", {"suggestion_id": suggestion_id})
        return result.get("code", "")

    async def approve_plugin(self, suggestion_id: int) -> str:
        result = await self._run_command("plugin_agent_approve", {"suggestion_id": suggestion_id})
        return result.get("enabled_command", "")

    async def reject_plugin(self, suggestion_id: int) -> None:
        await self._run_command("plugin_agent_reject", {"suggestion_id": suggestion_id})
