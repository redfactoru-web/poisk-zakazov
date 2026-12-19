import asyncio
import html

from aiohttp import web

from config import CHECK_INTERVAL_SEC, DB_PATH
from parsers import collect_all_leads
from store import LeadStore

STATUS_LABELS = {
    "new": "Новый",
    "me": "Взял я",
    "brother": "Взял брат",
    "skip": "Пропуск",
}

async def sync_leads(store: LeadStore) -> int:
    added = 0
    for lead in await collect_all_leads():
        lead_id = store.add_lead(
            lead["link"], lead["source"], lead["title"], lead["description"]
        )
        if lead_id is not None:
            added += 1
    return added

def render_card(row: dict) -> str:
    lid = row["id"]
    st = row["status"]
    label = STATUS_LABELS.get(st, st)
    title = html.escape(row["title"])
    source = html.escape(row["source"])
    link = html.escape(row["link"])
    desc = html.escape((row.get("description") or "")[:360])
    return (
        f'<div class="card st-{st}">'
        f'<div class="meta"><b>{label}</b> · {source}</div>'
        f'<a class="title" href="{link}" target="_blank">{title}</a>'
        f'<p>{desc}</p>'
        f'<form method="post" action="/status/{lid}" class="btns">'
        f'<button name="status" value="me">Взял я</button>'
        f'<button name="status" value="brother">Взял брат</button>'
        f'<button name="status" value="skip">Пропуск</button>'
        f'</form></div>'
    )

def build_app() -> web.Application:
    store = LeadStore(DB_PATH)
    app = web.Application()
    app["store"] = store

    async def index(request: web.Request) -> web.Response:
        rows = store.list_leads(120)
        cards = "".join(render_card(r) for r in rows) or "<p>Заказов пока нет — нажми «Обновить сейчас».</p>"
        page = (
            "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<title>Поиск заказов</title>"
            "<style>"
            "body{font-family:system-ui,sans-serif;max-width:900px;margin:20px auto;padding:0 14px;background:#111;color:#eee}"
            ".top{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px}"
            ".card{background:#1b1b1b;border:1px solid #333;border-radius:10px;padding:14px;margin-bottom:12px}"
            ".st-me{border-color:#2e7d32}.st-brother{border-color:#1565c0}.st-skip{opacity:.45}"
            ".meta{font-size:12px;color:#aaa;margin-bottom:6px}"
            ".title{color:#7cc4ff;font-size:16px;font-weight:600;text-decoration:none}"
            ".btns{display:flex;gap:8px;margin-top:10px}"
            "button{background:#2a2a2a;color:#eee;border:1px solid #444;border-radius:6px;padding:6px 12px;cursor:pointer}"
            "button:hover{background:#3a3a3a}"
            "</style></head><body>"
            f"<div class='top'><h2>Поиск заказов ({len(rows)})</h2>"
            "<form method='post' action='/scan'><button type='submit'>Обновить сейчас</button></form></div>"
            f"{cards}</body></html>"
        )
        return web.Response(text=page, content_type="text/html")

    async def scan_now(request: web.Request) -> web.Response:
        await sync_leads(store)
        raise web.HTTPFound("/")

    async def set_status(request: web.Request) -> web.Response:
        lead_id = int(request.match_info["id"])
        data = await request.post()
        status = str(data.get("status", "new"))
        if status in STATUS_LABELS:
            store.set_status(lead_id, status)
        raise web.HTTPFound("/")

    async def bg_loop(app_: web.Application) -> None:
        while True:
            try:
                await sync_leads(store)
            except Exception as exc:
                print(f"Ошибка фонового поиска: {exc}", flush=True)
            await asyncio.sleep(CHECK_INTERVAL_SEC)

    async def on_startup(app_: web.Application) -> None:
        app_["task"] = asyncio.create_task(bg_loop(app_))

    async def on_cleanup(app_: web.Application) -> None:
        app_["task"].cancel()
        store.close()

    app.router.add_get("/", index)
    app.router.add_post("/scan", scan_now)
    app.router.add_post("/status/{id}", set_status)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    from theme import inject_theme
    @web.middleware
    async def _theme_mw(request, handler):
        resp = await handler(request)
        if isinstance(resp, web.Response) and resp.content_type == "text/html" and resp.text:
            resp.text = inject_theme(resp.text)
        return resp
    app.middlewares.append(_theme_mw)
    return app

if __name__ == "__main__":
    web.run_app(build_app(), host="127.0.0.1", port=8080)
