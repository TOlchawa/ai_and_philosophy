"""Turn the posts in the repository root into Hugo content.

The posts stay untouched. This script reads files named like
`32.20260419.md` (English) and `32.20260419.pl.md` (Polish) and writes
copies with generated front matter into site/content/blog/.

- number  -> from the file name; it is also the URL: /blog/32/
- date    -> from the file name (YYYYMMDD); posts without one get FALLBACK_DATE
- title   -> from the first line that looks like a title

A post may start with its own front matter (a block between `---` lines).
Its values win; missing keys (date, slug, translationKey) are still generated,
so a fix of the title needs only one line:

    ---
    title: "Better title"
    ---

If the body repeats that title as a line (e.g. `**Better title**`), the line is
dropped, so the title is not shown twice. `draft: true` hides a post.
"""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "content" / "blog"

POST_NAME = re.compile(r"^(?P<num>\d+)(?:\.(?P<date>\d{8}))?(?P<pl>\.pl)?\.md$")
FALLBACK_DATE = "2025-11-07"  # first commit of the repository, for posts 1-4
URL_ONLY = re.compile(r"^\(?\s*https?://\S+\s*\)?$")
MAX_TITLE = 90


def clean(line: str) -> str:
    """Strip markdown heading and bold markers from a title line."""
    line = re.sub(r"^#+\s*", "", line.strip())
    line = line.replace("**", "").replace("__", "")
    return line.strip(" *_")


def split_title(text: str, fallback: str) -> tuple[str, str]:
    """Return (title, body). A short title line is removed from the body."""
    lines = text.splitlines()
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or line == "---" or URL_ONLY.match(line) or line.endswith(":"):
            continue
        title = clean(line)
        if not title:
            continue
        if len(title) <= MAX_TITLE:
            body = "\n".join(lines[:i] + lines[i + 1:])
            return title, body
        return title[:MAX_TITLE].rsplit(" ", 1)[0] + "…", text
    return fallback, text


POST_LINK = re.compile(
    r"\]\((?:\./)?(?P<num>\d+)(?:\.\d{8})?(?P<pl>\.pl)?\.md(?P<anchor>#[^)\s]*)?\)"
)


FRONT_MATTER = re.compile(r"\A---\n(?P<fm>.*?)\n---\n?", re.S)
FM_LINE = re.compile(r"^(?P<key>[A-Za-z_]+):\s*(?P<value>.*)$")


def split_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Return ({key: raw yaml value}, body) for a post with own front matter."""
    m = FRONT_MATTER.match(text)
    if not m:
        return {}, text
    meta = {}
    for line in m["fm"].splitlines():
        kv = FM_LINE.match(line.strip())
        if kv:
            meta[kv["key"]] = kv["value"]
    return meta, text[m.end():]


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return value


def drop_title_line(body: str, title: str) -> str:
    """Remove the first line that only repeats the title."""
    def norm(s: str) -> str:
        return s.strip().rstrip(".!").casefold()
    lines = body.splitlines()
    for i, raw in enumerate(lines):
        if raw.strip() and norm(clean(raw)) == norm(title):
            return "\n".join(lines[:i] + lines[i + 1:])
    return body


def rewrite_links(text: str) -> str:
    """Point links to other post files (e.g. `](15.20260111.md)`) at their pages."""
    def repl(m: re.Match) -> str:
        prefix = "/pl" if m["pl"] else ""
        return f"]({prefix}/blog/{int(m['num'])}/{m['anchor'] or ''})"
    return POST_LINK.sub(repl, text)


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    count = 0
    for path in sorted(ROOT.glob("*.md")):
        m = POST_NAME.match(path.name)
        if not m:
            continue
        num = int(m["num"])
        lang = "pl" if m["pl"] else "en"
        text = rewrite_links(path.read_text(encoding="utf-8"))

        meta, text = split_front_matter(text)
        d = m["date"]
        date = f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else FALLBACK_DATE
        # The minutes keep posts from the same day in their numbered order.
        date += f"T12:{num % 60:02d}:00Z"
        if "title" in meta:
            body = drop_title_line(text, unquote(meta["title"]))
        else:
            title, body = split_title(text, f"#{num}")
            meta["title"] = yaml_str(title)
        meta.setdefault("date", date)
        meta.setdefault("slug", f"\"{num}\"")
        meta.setdefault("translationKey", f"\"post-{num}\"")
        meta.setdefault("source", yaml_str(path.name))
        content = (
            "---\n"
            + "".join(f"{k}: {v}\n" for k, v in meta.items())
            + "---\n\n" + body.strip() + "\n"
        )
        (OUT / f"{num}.{lang}.md").write_text(content, encoding="utf-8")
        count += 1

    (OUT / "_index.en.md").write_text("---\ntitle: Blog\n---\n", encoding="utf-8")
    (OUT / "_index.pl.md").write_text("---\ntitle: Blog\n---\n", encoding="utf-8")
    print(f"Prepared {count} posts in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
