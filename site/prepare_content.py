"""Turn the posts in notes/ into Hugo content.

The posts stay untouched. This script reads files named like
`32.20260419.md` (English), `32.20260419.pl.md` (Polish), `.fr.md` (French)
and `.de.md` (German) and writes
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
POSTS = ROOT / "notes"
OUT = Path(__file__).resolve().parent / "content" / "blog"

LANGS = ("en", "pl", "fr", "de")  # "en" has no suffix; keep in sync with hugo.toml
POST_NAME = re.compile(r"^(?P<num>\d+)(?:\.(?P<date>\d{8}))?(?:\.(?P<lang>pl|fr|de))?\.md$")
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
    r"\]\((?:\./)?(?P<num>\d+)(?:\.\d{8})?(?:\.(?P<lang>pl|fr|de))?\.md(?P<anchor>#[^)\s]*)?\)"
)


FRONT_MATTER = re.compile(r"\A---\n(?P<fm>.*?)\n---\n?", re.S)
FM_LINE = re.compile(r"^(?P<key>[A-Za-z_]+):\s*(?P<value>.*)$")


def split_front_matter(text: str) -> tuple[str, dict[str, str], str]:
    """Return (raw yaml, {top-level key: value on its line}, body).

    The raw block is kept verbatim, so multi-line values, lists and nested
    maps survive; the dict only tells which top-level keys are present.
    """
    m = FRONT_MATTER.match(text)
    if not m:
        return "", {}, text
    keys = {}
    for line in m["fm"].splitlines():
        kv = FM_LINE.match(line)  # no strip: indented lines are nested keys
        if kv:
            keys[kv["key"]] = kv["value"]
    return m["fm"], keys, text[m.end():]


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
        prefix = f"/{m['lang']}" if m["lang"] else ""
        return f"]({prefix}/blog/{int(m['num'])}/{m['anchor'] or ''})"
    return POST_LINK.sub(repl, text)


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    count = 0
    for path in sorted(POSTS.glob("*.md")):
        m = POST_NAME.match(path.name)
        if not m:
            continue
        num = int(m["num"])
        lang = m["lang"] or "en"
        text = rewrite_links(path.read_text(encoding="utf-8"))

        raw_fm, keys, text = split_front_matter(text)
        d = m["date"]
        date = f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else FALLBACK_DATE
        # The minutes keep posts from the same day in their numbered order.
        date += f"T12:{num % 60:02d}:00Z"
        extra = {}
        if "title" in keys:
            title = unquote(keys["title"])
            # A folded/literal title (`title: >`) has no text on its line.
            body = drop_title_line(text, title) if title not in ("", ">", "|") else text
        else:
            title, body = split_title(text, f"#{num}")
            extra["title"] = yaml_str(title)
        defaults = {
            "date": date,
            "slug": f"\"{num}\"",
            "translationKey": f"\"post-{num}\"",
            "source": yaml_str(path.name),
        }
        extra.update({k: v for k, v in defaults.items() if k not in keys})
        lines = ([raw_fm] if raw_fm else []) + [f"{k}: {v}" for k, v in extra.items()]
        content = "---\n" + "\n".join(lines) + "\n---\n\n" + body.strip() + "\n"
        (OUT / f"{num}.{lang}.md").write_text(content, encoding="utf-8")
        count += 1

    for lang in LANGS:
        (OUT / f"_index.{lang}.md").write_text("---\ntitle: Blog\n---\n", encoding="utf-8")
    print(f"Prepared {count} posts in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
