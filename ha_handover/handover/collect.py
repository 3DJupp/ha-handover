"""Reads Home Assistant. Every call here is read-only."""
from __future__ import annotations

import asyncio
import logging
import os

import aiohttp

LOG = logging.getLogger(__name__)
COMMANDS = {
    "config": "get_config",
    "states": "get_states",
    "areas": "config/area_registry/list",
    "devices": "config/device_registry/list",
    "floors": "config/floor_registry/list",
    "entities": "config/entity_registry/list",
    "labels": "config/label_registry/list",
    "config_entries": "config_entries/get",
    "manifests": "manifest/list",
    "backup": "backup/info",
}
ESSENTIAL = ("config", "states", "areas", "devices")


class CollectError(RuntimeError):
    """Home Assistant could not be read."""


def connection(url: str | None = None, token: str | None = None) -> tuple[str, str]:
    """(websocket address, token). Inside the add-on through the Supervisor."""
    supervisor = os.environ.get("SUPERVISOR_TOKEN")
    if supervisor and not url:
        return "ws://supervisor/core/websocket", supervisor
    if not url or not token:
        raise CollectError("Please set --ha-url and the variable HA_TOKEN, or use --raw.")
    return url.rstrip("/").replace("http", "ws", 1) + "/api/websocket", token


class _Client:
    def __init__(self, ws):
        self.ws, self.id = ws, 0

    async def call(self, command: str, **data):
        """Result of the command, or None when Home Assistant refuses it."""
        self.id += 1
        await self.ws.send_json({"id": self.id, "type": command, **data})
        while True:
            msg = await self.ws.receive_json(timeout=60)
            if msg.get("id") == self.id and msg.get("type") == "result":
                if not msg.get("success"):
                    LOG.warning("%s: %s", command, (msg.get("error") or {}).get("message"))
                    return None
                return msg.get("result")


async def collect(url: str | None = None, token: str | None = None) -> dict:
    address, token = connection(url, token)
    try:
        async with aiohttp.ClientSession(trust_env=False) as http:
            async with http.ws_connect(address, max_msg_size=0) as ws:
                raw = await _read(ws, token)
            if not url and os.environ.get("SUPERVISOR_TOKEN"):
                raw["addons"] = await _addons(http, token)
                if raw["addons"] is None:
                    raw["missing"].append("apps")
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError, TypeError, ValueError) as e:
        # aiohttp raises TypeError when the connection closes instead of sending JSON
        raise CollectError(f"Home Assistant cannot be reached: {e}") from e
    return raw


async def _read(ws, token) -> dict:
    first = await ws.receive_json(timeout=30)
    if first.get("type") == "auth_required":
        await ws.send_json({"type": "auth", "access_token": token})
        first = await ws.receive_json(timeout=30)
    if first.get("type") != "auth_ok":
        raise CollectError("Home Assistant did not accept the login")
    client = _Client(ws)
    raw: dict = {"missing": []}
    for key, command in COMMANDS.items():
        raw[key] = await client.call(command)
        if raw[key] is None:
            if key in ESSENTIAL:
                raise CollectError(f"Home Assistant did not provide {key}")
            raw["missing"].append(key)
    registry = {e["entity_id"]: e for e in raw["entities"] or []}
    raw["automations"] = []
    for s in raw["states"]:
        if s["entity_id"].startswith("automation."):
            got = await client.call("automation/config", entity_id=s["entity_id"])
            e = registry.get(s["entity_id"], {})
            raw["automations"].append({
                "entity_id": s["entity_id"], "state": s["state"],
                "name": (s.get("attributes") or {}).get("friendly_name"),
                "config": (got or {}).get("config"),
                "area_id": e.get("area_id"), "labels": e.get("labels") or []})
    # keep only what the folder needs: no coordinates, no readings
    raw["states"] = [{"entity_id": s["entity_id"],
                      "attributes": {"friendly_name": (s.get("attributes") or {}).get("friendly_name")}}
                     for s in raw["states"]]
    keep = ("version", "time_zone", "language", "location_name")
    raw["config"] = {k: raw["config"].get(k) for k in keep}
    return raw


async def _addons(http, token) -> list | None:
    """The default Supervisor role may read /supervisor/info, but not the list at /addons."""
    try:
        async with http.get("http://supervisor/supervisor/info", headers={"Authorization": f"Bearer {token}"},
                            timeout=aiohttp.ClientTimeout(total=30)) as r:
            r.raise_for_status()
            return ((await r.json()).get("data") or {}).get("addons") or []
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
        LOG.warning("Supervisor: %s", e)
        return None
