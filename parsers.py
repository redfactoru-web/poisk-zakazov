import html
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

import aiohttp

from config import HTML_SOURCES, PROXY_URL, RSS_FEEDS, TG_CHANNELS

def clean_text(raw: str) -> str:
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def parse_rss_or_html(body: str, source: str, base_url: str) -> list[dict]:
    items: list[dict] = []
    try:
        root = ET.fromstring(body)
        for node in root.findall(".//item"):
            title = clean_text(node.findtext("title") or "")
            link = (node.findtext("link") or "").strip()
            desc = clean_text(node.findtext("description") or "")[:900]
            if title and link:
                items.append({"source": source, "title": title, "link": link, "description": desc})
        if items:
            return items
    except ET.ParseError:
        pass
    return parse_html_links(body, source, base_url)

def parse_html_links(page_html: str, source: str, base_url: str) -> list[dict]:
    items: list[dict] = []
    seen: set[str] = set()
    for href, inner in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page_html, re.S | re.I):
        if not re.search(r"/(tasks|projects)/\d+", href):
            continue
        link = urljoin(base_url, href.strip().split("#")[0])
        title = clean_text(inner)
        if len(title) < 8 or link in seen:
            continue
        seen.add(link)
        items.append({"source": source, "title": title[:200], "link": link, "description": ""})
    if "kwork" in base_url:
        import json
        m_wants = re.search(r'"wants"\s*:\s*(\[)', page_html)
        if m_wants:
            try:
                wants, _ = json.JSONDecoder().raw_decode(page_html, m_wants.start(1))
                for w in wants:
                    if not isinstance(w, dict):
                        continue
                    pid = w.get("id")
                    raw_title = w.get("name") or w.get("title") or ""
                    if not pid or not raw_title:
                        continue
                    link = "https://kwork.ru" + "/projects/" + str(pid) + "/view"
                    if link in seen:
                        continue
                    seen.add(link)
                    desc = clean_text(str(w.get("description") or ""))[:900]
                    items.append({"source": source, "title": clean_text(str(raw_title))[:200], "link": link, "description": desc})
            except Exception:
                pass
    return items

def parse_tg_channel(page_html: str, channel: str) -> list[dict]:
    items: list[dict] = []
    blocks = re.findall(
        r'data-post=["\']([^"\']+)["\'].*?tgme_widget_message_text[^>]*>(.*?)</div>',
        page_html,
        re.S | re.I,
    )
    for post_id, raw_msg in blocks[-15:]:
        text = clean_text(raw_msg)
        if len(text) < 12:
            continue
        title = text[:120] + ("..." if len(text) > 120 else "")
        link = f"https://t.me{post_id.lstrip('/')}"
        items.append({"source": f"TG @{channel}", "title": title, "link": link, "description": text[:900]})
    return items

async def fetch_text(session: aiohttp.ClientSession, url: str) -> str:
    try:
        async with session.get(url, proxy=PROXY_URL, timeout=aiohttp.ClientTimeout(total=15)) as resp:
            if resp.status == 200:
                return await resp.text(errors="replace")
    except Exception:
        pass
    return ""

async def collect_all_leads() -> list[dict]:
    found: list[dict] = []
    async with aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"}) as session:
        for source, url in RSS_FEEDS:
            raw = await fetch_text(session, url)
            if raw:
                found.extend(parse_rss_or_html(raw, source, url))
        for source, url in HTML_SOURCES:
            raw = await fetch_text(session, url)
            if raw:
                found.extend(parse_html_links(raw, source, url))
        if PROXY_URL:
            for channel in TG_CHANNELS:
                raw = await fetch_text(session, f"https://t.me{channel}")
                if raw:
                    found.extend(parse_tg_channel(raw, channel))
    return found

