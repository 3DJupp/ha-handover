import pytest
from aiohttp import web

import homes
from handover.collect import COMMANDS, CollectError, collect
from handover.render import build


def fake_ha(refuse=(), token="good"):
    seen = []

    async def ws(request):
        s = web.WebSocketResponse()
        await s.prepare(request)
        await s.send_json({"type": "auth_required"})
        ok = (await s.receive_json())["access_token"] == token
        await s.send_json({"type": "auth_ok" if ok else "auth_invalid"})
        home, by_command = homes.large(), {v: k for k, v in COMMANDS.items()}
        home["states"] = [{**x, "state": "home", "attributes": {**x["attributes"], "latitude": 51.23}} for x in home["states"]]
        home["states"] += [{"entity_id": a["entity_id"], "state": a["state"], "attributes": {}} for a in home["automations"]]
        async for m in s:
            q = m.json()
            seen.append(q["type"])
            if q["type"] in refuse:
                await s.send_json({"id": q["id"], "type": "result", "success": False, "error": {"message": "no"}})
                continue
            if q["type"] == "automation/config":
                result = {"config": next(a["config"] for a in home["automations"] if a["entity_id"] == q["entity_id"])}
            else:
                result = home[by_command[q["type"]]]
            await s.send_json({"id": q["id"], "type": "result", "success": True, "result": result})
        return s

    app = web.Application()
    app.router.add_get("/api/websocket", ws)
    return app, seen


async def test_reads_only_and_drops_positions(aiohttp_server):
    app, seen = fake_ha()
    raw = await collect(str((await aiohttp_server(app)).make_url("/")), "good")
    assert set(seen) == {*COMMANDS.values(), "automation/config"}
    assert "51.23" not in str(raw) and raw["missing"] == []
    assert "Rollladen abends" in build(raw, {}, "emergency")["html"]


async def test_missing_optional_data(aiohttp_server):
    app, _ = fake_ha(refuse=["backup/info", "config/floor_registry/list", "manifest/list", "automation/config"])
    raw = await collect(str((await aiohttp_server(app)).make_url("/")), "good")
    assert raw["missing"] == ["floors", "manifests", "backup"]
    assert build(raw, {}, "technical")["html"]


async def test_errors_are_clear(aiohttp_server):
    app, _ = fake_ha(refuse=["get_states"])
    url = str((await aiohttp_server(app)).make_url("/"))
    for u, token in ((url, "bad"), (url, "good"), ("http://127.0.0.1:1", "good"), (None, None)):
        with pytest.raises(CollectError):
            await collect(u, token)
