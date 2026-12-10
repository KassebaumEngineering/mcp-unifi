"""FastMCP 4.2.5 serves ``subscriptions/listen`` by default. This server does not.

The streams are change-event channels for tool, prompt, and resource list
updates. Nothing here publishes those events, so ``build_server`` turns the
flag off unless ``FASTMCP_ENABLE_SUBSCRIPTIONS_LISTEN`` is set in the process
environment. The assertions below are the wire behavior, not the setting: no
subscription bus, ``listChanged`` / ``resources.subscribe`` advertised false,
and ``subscriptions/listen`` answered with method-not-found.
"""

from __future__ import annotations

import pytest
from fastmcp import Client
from mcp import types as mt
from mcp.shared.exceptions import MCPError

from mcp_unifi.config import Settings
from mcp_unifi.server import build_server


def _settings() -> Settings:
    return Settings(
        stub_mode=True,
        log_format="text",
        mcp_transport="stdio",
        auth_required=False,
    )


def test_listen_streams_are_off_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FASTMCP_ENABLE_SUBSCRIPTIONS_LISTEN", raising=False)
    server = build_server(_settings())
    assert server._mcp_server.subscriptions is None


def test_listen_streams_follow_an_explicit_true(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FASTMCP_ENABLE_SUBSCRIPTIONS_LISTEN", "true")
    server = build_server(_settings())
    assert server._mcp_server.subscriptions is not None


def test_listen_streams_stay_off_when_explicitly_false(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FASTMCP_ENABLE_SUBSCRIPTIONS_LISTEN", "false")
    server = build_server(_settings())
    assert server._mcp_server.subscriptions is None


async def test_disabled_listen_is_not_advertised_or_served(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("FASTMCP_ENABLE_SUBSCRIPTIONS_LISTEN", raising=False)
    server = build_server(_settings())
    async with Client(server) as client:
        caps = client.server_capabilities
        assert caps is not None
        assert caps.tools is not None
        assert caps.tools.list_changed is False
        assert caps.resources is not None
        assert caps.resources.list_changed is False
        assert caps.resources.subscribe is False
        with pytest.raises(MCPError) as exc_info:
            async with client.listen(tools_list_changed=True):
                pass
        assert exc_info.value.error.code == mt.METHOD_NOT_FOUND
