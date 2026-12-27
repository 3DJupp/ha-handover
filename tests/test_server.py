import re

import pytest

import homes
from handover import answers as qa
from handover.collect import CollectError
from handover.server import APP, create_app


@pytest.fixture
async def client(aiohttp_client, tmp_path):
    async def collector():
        return homes.large()
    (tmp_path / "data").mkdir()
    return await aiohttp_client(create_app(tmp_path / "data", tmp_path / "share", collector))


def fields(html):
    """The form as a browser would send it, without changes."""
    html = re.sub(r"<template>.*?</template>", "", html, flags=re.S)
    out = []
    for tag in re.findall(r"<input[^>]*>", html):
        a = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        if a["type"] != "checkbox" or " checked" in tag:
            out.append((a["name"], a.get("value", "on")))
    out += re.findall(r'<textarea name="([^"]+)"[^>]*>\n(.*?)</textarea>', html, flags=re.S)
    for name, body in re.findall(r'<select name="([^"]+)">(.*?)</select>', html, flags=re.S):
        out.append((name, (re.findall(r'value="([^"]*)" selected', body) or [""])[0]))
    return out


async def test_pages(client):
    for path in ("/", "/questionnaire", "/review", "/preview/sale", "/preview/sale/document"):
        r = await client.get(path)
        text = await r.text()
        assert r.status == 200, path
        assert not re.search(r"\b(ui|form|doc|roles)\.\w+", re.sub(r"<style>.*?</style>", "", text, flags=re.S)), path
    assert (await client.get("/preview/nope")).status == 404


async def test_explanations_stand_below_the_field(client):
    text = await (await client.get("/questionnaire")).text()
    ids = re.findall(r'\bid="([^"]+)"', text)
    assert "house-summary-hint" in ids and len(ids) == len(set(ids))
    assert set(re.findall(r'aria-describedby="([^"]+)"', text)) <= set(ids)
    label = re.search(r"<label>([^<]*)<textarea name=\"house-summary\"", text)[1]
    assert len(label.strip()) < 40


async def test_save_unchanged_form_and_reload(client):
    form = fields(await (await client.get("/questionnaire")).text())
    form += [("contacts-1001-name", "Alex & Co"), ("contacts-1001-sale", "on"), ("emergency_steps", "ignored")]
    r = await client.post("/questionnaire", data=form)
    assert r.status == 200
    a = qa.load(client.app[APP].answers_file)
    assert a["house"]["name"] == "Haus Lindenweg"
    assert a["contacts"][-1]["name"] == "Alex & Co" and a["contacts"][-1]["sale"]
    assert [x["what"] for x in a["locations"]][0] == "Home-Assistant-Server"
    assert "Alex &amp; Co" in await (await client.get("/questionnaire")).text()


async def test_password_warning(client):
    await client.post("/questionnaire", data={"access-1-what": "HA", "access-1-where": f"Passwort: {homes.SECRET}"})
    assert 'role="alert"' in await (await client.get("/")).text()
    assert homes.SECRET not in await (await client.get("/preview/emergency/document")).text()


async def test_review_is_kept_and_survives_the_questionnaire(client):
    html = await (await client.get("/review")).text()
    await client.post("/review", data=fields(html))
    assert not any(qa.load(client.app[APP].answers_file)["review"].values()), "nothing changed, nothing stored"
    lamp = f"{7:032x}"
    form = [x for x in fields(html) if x[0] not in (f"state:{lamp}", f"note:{lamp}")]
    form += [("hide_areas", "bad"), ("hide_devices", f"{8:032x}"), (f"state:{lamp}", "no"), (f"note:{lamp}", ""),
             ("important", "automation.rollladen_abends")]
    await client.post("/review", data=form)
    await client.post("/questionnaire", data={"house-name": "x"})
    review = qa.load(client.app[APP].answers_file)["review"]
    assert review["hidden_areas"] == ["bad"] and review["offline"] == {lamp: {"state": "no", "note": ""}}
    assert review["important"] == {"automation.rollladen_abends": True}
    doc = await (await client.get("/preview/emergency/document")).text()
    assert "Fernseher" not in doc and "Thermostat" not in doc


async def test_create_view_delete(client, tmp_path):
    r = await client.post("/create/emergency")
    assert "Mappe gespeichert." in await r.text()
    assert {p.name for p in (tmp_path / "share").iterdir()} == {"handover-emergency.html", "handover-emergency.pdf"}
    assert (await client.get("/files/handover-emergency.pdf")).content_type == "application/pdf"
    for name in ("questionnaire.yaml", "..%2Fquestionnaire.yaml", "handover-x.html"):
        assert (await client.get(f"/files/{name}")).status == 404
    await client.post("/delete/handover-emergency.html")
    assert not list((tmp_path / "share").iterdir())


async def test_failed_pdf_leaves_no_old_one(client, tmp_path, monkeypatch):
    await client.post("/create/sale")

    def broken(*_):
        raise OSError("no pango")
    monkeypatch.setattr("handover.server.write_pdf", broken)
    assert "PDF konnte nicht" in await (await client.post("/create/sale")).text()
    assert {p.name for p in (tmp_path / "share").iterdir()} == {"handover-sale.html"}


async def test_home_assistant_down(aiohttp_client, tmp_path):
    async def collector():
        raise CollectError("restarting")
    c = await aiohttp_client(create_app(tmp_path, None, collector))
    assert "cannot be reached" in await (await c.get("/")).text()
    assert (await c.get("/questionnaire")).status == 200
    await c.post("/questionnaire", data={"house-name": "Kept"})
    assert qa.load(tmp_path / "questionnaire.yaml")["house"]["name"] == "Kept"
    r = await c.get("/review", headers={"Accept-Language": "de-DE,de;q=0.9"})
    assert r.status == 503 and "nicht erreichbar" in await r.text()


async def test_ingress(aiohttp_client, client, tmp_path):
    base = "/api/hassio_ingress/abc-_1"
    r = await client.get("/", headers={"X-Ingress-Path": base})
    assert f'<base href="{base}/">' in await r.text()
    r = await client.post("/questionnaire", data={}, headers={"X-Ingress-Path": base}, allow_redirects=False)
    assert r.headers["Location"] == f"{base}/?msg=saved"
    outside = await aiohttp_client(create_app(tmp_path, None, ingress_only=True))
    assert (await outside.get("/")).status == 403
