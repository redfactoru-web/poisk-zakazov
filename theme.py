STYLE_AND_JS = """
<style>
  :root {
    --bg: #0f1115;
    --panel: #171a21;
    --panel-2: #1e232d;
    --border: #2a3140;
    --text: #e8ecf3;
    --muted: #98a2b3;
    --accent: #4f8cff;
    --accent-hover: #6ba0ff;
    --ok: #22c55e;
    --warn: #f59e0b;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: radial-gradient(1200px 600px at 10% -10%, #182235 0%, var(--bg) 55%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    line-height: 1.45;
  }
  body {
    max-width: 1120px;
    margin: 0 auto;
    padding: 24px 18px 64px;
  }
  h1, h2, h3 {
    margin-top: 0;
    letter-spacing: -0.02em;
  }
  a {
    color: var(--accent);
    text-decoration: none;
  }
  a:hover {
    color: var(--accent-hover);
    text-decoration: underline;
  }
  button, select, input[type="submit"] {
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 14px;
    cursor: pointer;
    transition: border-color .15s, background .15s, transform .08s;
  }
  button:hover, input[type="submit"]:hover {
    border-color: var(--accent);
    background: #242b38;
  }
  button:active { transform: translateY(1px); }
  form[action="/scan"] button, form[action="/scan"] input[type="submit"] {
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    border-color: transparent;
    color: #fff;
    font-weight: 600;
  }
  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0 10px;
  }
  th {
    color: var(--muted);
    font-weight: 600;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: .04em;
    text-align: left;
    padding: 4px 12px;
  }
  td {
    background: var(--panel);
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
    padding: 12px;
    vertical-align: top;
  }
  td:first-child { border-left: 1px solid var(--border); border-radius: 12px 0 0 12px; }
  td:last-child { border-right: 1px solid var(--border); border-radius: 0 12px 12px 0; }
  article, .card, .lead, .item {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 12px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, .22);
  }
  #pz-toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 12px 14px;
    margin: 16px 0 20px;
  }
  #pz-search {
    flex: 1 1 240px;
    background: var(--bg);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 14px;
    outline: none;
  }
  #pz-search:focus { border-color: var(--accent); }
  .pz-chip {
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 13px;
    border: 1px solid var(--border);
    background: var(--panel-2);
    color: var(--muted);
    cursor: pointer;
  }
  .pz-chip.active {
    background: rgba(79, 140, 255, .18);
    border-color: var(--accent);
    color: var(--text);
    font-weight: 600;
  }
  #pz-count {
    color: var(--muted);
    font-size: 13px;
    margin-left: auto;
  }
  .pz-hidden { display: none !important; }
</style>
<script>
document.addEventListener("DOMContentLoaded", () => {
  const rows = Array.from(
    document.querySelectorAll("tbody tr, article, .card, .lead, .item")
  ).filter(el => el.querySelector('a[href^="http"]'));
  if (!rows.length) return;

  const bar = document.createElement("div");
  bar.id = "pz-toolbar";

  const input = document.createElement("input");
  input.id = "pz-search";
  input.type = "search";
  input.placeholder = "Поиск по названию, описанию или площадке...";
  bar.appendChild(input);

  const sources = ["Все", "Kwork", "FL.ru", "TG"];
  let activeSrc = "Все";

  const countEl = document.createElement("span");
  countEl.id = "pz-count";

  function applyFilter() {
    const q = input.value.trim().toLowerCase();
    let shown = 0;
    for (const el of rows) {
      const txt = el.innerText.toLowerCase();
      const matchSrc = activeSrc === "Все" || txt.includes(activeSrc.toLowerCase());
      const matchQ = !q || txt.includes(q);
      const ok = matchSrc && matchQ;
      el.classList.toggle("pz-hidden", !ok);
      if (ok) shown++;
    }
    countEl.textContent = `Показано: ${shown} из ${rows.length}`;
  }

  for (const s of sources) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pz-chip" + (s === "Все" ? " active" : "");
    btn.textContent = s;
    btn.addEventListener("click", () => {
      activeSrc = s;
      bar.querySelectorAll(".pz-chip").forEach(b => b.classList.toggle("active", b === btn));
      applyFilter();
    });
    bar.appendChild(btn);
  }

  bar.appendChild(countEl);
  input.addEventListener("input", applyFilter);

  const first = rows[0].closest("table") || rows[0].parentElement;
  first.parentNode.insertBefore(bar, first);
  applyFilter();
});
</script>
"""

def inject_theme(html: str) -> str:
    if "pz-toolbar" in html:
        return html
    if "</head>" in html:
        return html.replace("</head>", STYLE_AND_JS + "\n</head>", 1)
    return STYLE_AND_JS + "\n" + html
