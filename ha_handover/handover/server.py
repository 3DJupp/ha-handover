"""Web interface of the add-on, shown inside Home Assistant through Ingress."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import shutil
import time
from pathlib import Path

from aiohttp import web

from . import answers as qa
from .collect import CollectError, collect
from .i18n import Translator, available, pick_language
from .render import ROLES, build, environment, write_pdf
from .scrub import Scrubber
from .snapshot import build_snapshot

LOG = logging.getLogger("handover")
INGRESS_GATEWAY = "172.30.32.2"
CACHE_SECONDS = 120
FILE = re.compile(rf"handover-({'|'.join(ROLES)})\.(html|pdf)")
DOC_HEADERS = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
               "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class Handover:
    def __init__(self, data: Path, share: Path | None, collector):
        self.answers_file = data / "questionnaire.yaml"
        self.out = data / "output"
        self.share, self.collector = share, collector
        self.raw, self.read_at = None, 0.0
        self.lock = asyncio.Lock()

    async def home(self) -> dict:
        """Data from Home Assistant, kept for a short while so that pages load quickly."""
        async with self.lock:
            if self.raw is None or time.monotonic() - self.read_at > CACHE_SECONDS:
                self.raw = await self.collector()
                self.read_at = time.monotonic()
            return self.raw

    async def home_or_none(self) -> dict | None:
        try:
            return await self.home()
        except CollectError as e:
            LOG.warning("%s", e)
            return None

    def translator(self, request) -> Translator:
        wanted = [x.split(";")[0].strip() for x in request.headers.get("Accept-Language", "").split(",")]
        return Translator(pick_language(((self.raw or {}).get("config") or {}).get("language"), *wanted))


APP = web.AppKey("handover", Handover)


def page(request, name: str, status: int = 200, **values) -> web.Response:
    base = request.headers.get("X-Ingress-Path", "")
    if not re.fullmatch(r"/[\w/-]*", base):
        base = ""
    t = values.pop("t", None) or request.app[APP].translator(request)
    html = environment().get_template(name).render(
        t=t, base=base + "/", msg=values.pop("msg", ""), error=values.pop("error", ""), **values)
    return web.Response(text=html, content_type="text/html", status=status, headers={"Cache-Control": "no-store"})


def back(request, path: str) -> web.HTTPSeeOther:
    base = request.headers.get("X-Ingress-Path", "")
    return web.HTTPSeeOther((base if re.fullmatch(r"/[\w/-]*", base) else "") + path)


@web.middleware
async def errors(request, handler):
    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except CollectError as e:
        LOG.warning("%s", e)
        t = request.app[APP].translator(request)
        return page(request, "message.html", 503, t=t, error=t("ui.ha_error"))
    except qa.AnswersError as e:
        LOG.error("%s", e)
        return page(request, "message.html", 500, error=str(e))
    except Exception:  # noqa: BLE001
        LOG.exception("Request failed")
        t = request.app[APP].translator(request)
        return page(request, "message.html", 500, t=t, error=t("ui.error"))


@web.middleware
async def only_ingress(request, handler):
    if request.remote != INGRESS_GATEWAY:
        raise web.HTTPForbidden()
    return await handler(request)


def secrets_in(answers: dict) -> int:
    s = Scrubber(replace_people=False, network=False)
    s.tree({k: v for k, v in answers.items() if k not in ("review", "settings")}, skip=("offline",))
    return s.hits


async def index(request):
    app = request.app[APP]
    raw = await app.home_or_none()
    t = app.translator(request)
    answers = qa.complete(qa.load(app.answers_file), raw, t)
    msg = request.query.get("msg", "")
    files = [{"name": p.name, "role": m[1], "pdf": p.with_suffix(".pdf").exists(),
              "date": time.strftime(t("date_format"), time.localtime(p.stat().st_mtime))}
             for p in sorted(app.out.glob("*.html")) if (m := FILE.fullmatch(p.name))]
    return page(request, "index.html", t=t, roles=list(ROLES), files=files, open=qa.open_items(answers),
                filtered=secrets_in(answers), error="" if raw else t("ui.ha_error"),
                msg=t(f"ui.{msg}") if msg in ("saved", "created", "created_no_pdf") else "")


async def questionnaire(request):
    app = request.app[APP]
    raw = await app.home_or_none()
    t = app.translator(request)
    saved = qa.load(app.answers_file)
    return page(request, "questionnaire.html", t=t, schema=qa.SCHEMA, a=qa.complete(saved, raw, t),
                languages=available(), offline=qa.OFFLINE, fresh="house" not in saved)


async def save_questionnaire(request):
    app = request.app[APP]
    form = await request.post()
    data = {}
    for section, (kind, fields, _) in qa.SCHEMA.items():
        if kind == "lines":
            data[section] = form.get(section, "")
        elif kind == "fields":
            data[section] = {f: form.get(f"{section}-{f}", "") for f in fields}
        else:
            rows: dict[str, dict] = {}
            for key, value in form.items():
                parts = key.split("-")
                if len(parts) == 3 and parts[0] == section and parts[2] in fields:
                    rows.setdefault(parts[1], {})[parts[2]] = value
            data[section] = list(rows.values())
    old = qa.load(app.answers_file)
    qa.save(app.answers_file, {**data, "review": old.get("review")})
    raise back(request, "/?msg=saved")


async def review(request):
    app = request.app[APP]
    raw = await app.home()
    answers = qa.load(app.answers_file)
    t = app.translator(request)
    s = build_snapshot(raw, answers, t, for_review=True)
    r = {**{k: typ() for k, typ in qa.REVIEW.items()}, **answers.get("review", {})}
    return page(request, "review.html", t=t, s=s, r=r, offline=qa.OFFLINE)


async def save_review(request):
    app = request.app[APP]
    form = await request.post()
    answers = qa.load(app.answers_file)
    old = {**{k: typ() for k, typ in qa.REVIEW.items()}, **answers.get("review", {})}
    new = {}
    # settings for things that are not on the page right now are kept
    for kind in ("areas", "devices", "automations"):
        seen = set(form.getall(f"seen_{kind}", []))
        new[f"hidden_{kind}"] = sorted((set(old[f"hidden_{kind}"]) - seen) | set(form.getall(f"hide_{kind}", [])))
    new["offline"] = {k: v for k, v in old["offline"].items() if k not in form.getall("seen_devices", [])}
    for did in form.getall("seen_devices", []):
        state, note = form.get(f"state:{did}", ""), form.get(f"note:{did}", "").strip()
        if state in qa.OFFLINE or note:
            new["offline"][did] = {"state": state if state in qa.OFFLINE else "", "note": note}
    important = set(form.getall("important", []))
    new["important"] = {k: v for k, v in old["important"].items() if k not in form.getall("seen_automations", [])}
    for aid in form.getall("seen_automations", []):
        # store only what differs from the label in Home Assistant, so that labels keep working
        if (aid in important) != (aid in form.getall("labelled", [])):
            new["important"][aid] = aid in important
    answers["review"] = new
    qa.save(app.answers_file, answers)
    raise back(request, "/?msg=saved")


def _role(request) -> str:
    role = request.match_info["role"]
    if role not in ROLES:
        raise web.HTTPNotFound()
    return role


async def _build(request) -> dict:
    app = request.app[APP]
    raw = await app.home()
    return await asyncio.to_thread(build, raw, qa.load(app.answers_file), _role(request))


async def preview(request):
    app = request.app[APP]
    role = _role(request)
    result = await _build(request)
    return page(request, "preview.html", t=app.translator(request), role=role, filtered=result["filtered"],
                warnings=result["snapshot"]["warnings"] if role != "sale" else [])


async def preview_document(request):
    return web.Response(text=(await _build(request))["html"], content_type="text/html", headers=DOC_HEADERS)


def _write(app: Handover, role: str, html: str) -> bool:
    """Saves HTML and PDF. False when only the PDF failed."""
    app.out.mkdir(parents=True, exist_ok=True)
    target = app.out / f"handover-{role}.html"
    pdf = target.with_suffix(".pdf")
    target.write_text(html, encoding="utf-8")
    pdf.unlink(missing_ok=True)     # never leave an old PDF next to a new page
    try:
        write_pdf(html, pdf)
    except Exception:  # noqa: BLE001
        LOG.exception("PDF failed")
        pdf.unlink(missing_ok=True)
    if app.share:
        try:
            app.share.mkdir(parents=True, exist_ok=True)
            for f in (target, pdf):
                if f.exists():
                    shutil.copy(f, app.share / f.name)
                else:
                    (app.share / f.name).unlink(missing_ok=True)
        except OSError:
            LOG.exception("Could not copy to %s", app.share)
    return pdf.exists()


async def create(request):
    app = request.app[APP]
    result = await _build(request)
    ok = await asyncio.to_thread(_write, app, _role(request), result["html"])
    raise back(request, "/?msg=" + ("created" if ok else "created_no_pdf"))


def _file(request) -> str:
    name = request.match_info["name"]
    if not FILE.fullmatch(name):
        raise web.HTTPNotFound()
    return name


async def view(request):
    path = request.app[APP].out / _file(request)
    if not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers=DOC_HEADERS if path.suffix == ".html" else {"Cache-Control": "no-store"})


async def delete(request):
    app = request.app[APP]
    name = Path(_file(request))
    for folder in filter(None, (app.out, app.share)):
        for suffix in (".html", ".pdf"):
            (folder / name.with_suffix(suffix)).unlink(missing_ok=True)
    raise back(request, "/")


def create_app(data: Path, share: Path | None = None, collector=collect, ingress_only=False) -> web.Application:
    app = web.Application(middlewares=[*([only_ingress] if ingress_only else []), errors],
                          client_max_size=8 * 1024 * 1024,
                          client_max_fields=50_000)     # the review page has several fields per device
    app[APP] = Handover(data, share, collector)
    app.add_routes([
        web.get("/", index),
        web.get("/questionnaire", questionnaire), web.post("/questionnaire", save_questionnaire),
        web.get("/review", review), web.post("/review", save_review),
        web.get("/preview/{role}", preview), web.get("/preview/{role}/document", preview_document),
        web.post("/create/{role}", create),
        web.get("/files/{name}", view), web.post("/delete/{name}", delete),
    ])
    return app


def main() -> None:
    data = Path(os.environ.get("HANDOVER_DATA", "/data"))
    options = {}
    if (data / "options.json").exists():
        options = json.loads((data / "options.json").read_text(encoding="utf-8"))
    logging.basicConfig(level=str(options.get("log_level", "info")).upper(),
                        format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("weasyprint").setLevel(logging.ERROR)
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    addon = bool(os.environ.get("SUPERVISOR_TOKEN"))
    app = create_app(data, Path("/share/ha-handover") if addon else None, ingress_only=addon,
                     collector=collect if addon else
                     lambda: collect(os.environ.get("HA_URL"), os.environ.get("HA_TOKEN")))
    web.run_app(app, host="0.0.0.0" if addon else "127.0.0.1", port=8099, access_log=None)


if __name__ == "__main__":
    main()
