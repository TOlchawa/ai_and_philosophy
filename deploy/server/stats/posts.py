#!/usr/bin/env python3
"""Turn GoAccess JSON into a plain table of visits per blog post.

Usage: posts.py data.json /var/www/olchawa.net > posts.html
Post URLs look like /blog/88/, /pl/blog/88/, /fr/blog/88/, /de/blog/88/.
Counts for one post are added up across languages. Titles come from the
deployed English page (or the first language that has one).
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

POST = re.compile(r"^/(?:(pl|fr|de)/)?blog/(\d+)/?$")
LANGS = ["en", "pl", "fr", "de"]


def title_of(site: Path, num: str) -> str:
    for prefix in ["", "pl/", "fr/", "de/"]:
        page = site / f"{prefix}blog/{num}/index.html"
        try:
            m = re.search(r"<title>(.*?)</title>", page.read_text("utf-8"), re.S)
        except OSError:
            continue
        if m:
            return html.unescape(m.group(1)).rsplit(" · ", 1)[0].strip()
    return f"#{num}"


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    site = Path(sys.argv[2])
    posts: dict[str, dict] = {}
    for item in data.get("requests", {}).get("data", []):
        path = item.get("data", "").split("?", 1)[0]
        m = POST.match(path)
        if not m:
            continue
        lang, num = m.group(1) or "en", m.group(2)
        p = posts.setdefault(num, {"hits": 0, "visitors": 0, "langs": dict.fromkeys(LANGS, 0)})
        hits = item.get("hits", {}).get("count", 0)
        p["hits"] += hits
        p["visitors"] += item.get("visitors", {}).get("count", 0)
        p["langs"][lang] += hits

    rows = []
    for num, p in sorted(posts.items(), key=lambda kv: (-kv[1]["visitors"], -kv[1]["hits"])):
        langs = " ".join(f"{l.upper()}&nbsp;{n}" for l, n in p["langs"].items() if n)
        rows.append(
            f'<tr><td class="n">{num}</td><td><a href="/blog/{num}/">{html.escape(title_of(site, num))}</a></td>'
            f'<td class="n">{p["visitors"]}</td><td class="n">{p["hits"]}</td><td>{langs}</td></tr>'
        )
    general = data.get("general", {})
    period = f'{general.get("start_date", "?")} – {general.get("end_date", "?")}'
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Wejścia na wpisy · olchawa.net</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}}
table{{border-collapse:collapse;width:100%}} td,th{{padding:.3rem .5rem;border-bottom:1px solid #ddd;text-align:left}}
.n{{text-align:right;font-variant-numeric:tabular-nums}} small{{color:#666}}
</style></head><body>
<h1>Wejścia na wpisy</h1>
<p><small>Z logów serwera, bez botów (na ile GoAccess je rozpoznaje). Okres: {html.escape(period)}.
Odświeżane co godzinę, ostatnio {now}. <a href="./">Pełny raport GoAccess</a></small></p>
<table><thead><tr><th class="n">#</th><th>Wpis</th><th class="n">Goście*</th><th class="n">Odsłony</th><th>Języki (odsłony)</th></tr></thead>
<tbody>
{chr(10).join(rows) or '<tr><td colspan="5">Jeszcze brak danych.</td></tr>'}
</tbody></table>
<p><small>* Suma dziennych unikalnych odwiedzających każdego adresu (IP + przeglądarka, GoAccess liczy
osobno dla każdego dnia i każdej wersji językowej). Ta sama osoba czytająca wpis dwa dni z rzędu
albo w dwóch językach liczy się więc dwa razy. To szacunek z góry, nie dokładna liczba osób.</small></p>
</body></html>""")


if __name__ == "__main__":
    main()
