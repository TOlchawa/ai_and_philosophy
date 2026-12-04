"""Turn your LinkedIn posts into Markdown files shaped like the blog posts.

Two sources are supported, so you can use whichever you have:

1. LinkedIn's official data export ("Get a copy of your data"): the whole
   .zip, or just the Shares.csv from inside it.
2. The JSON file saved by the Chrome extension in ./chrome-extension.

Usage (Python 3.9+, standard library only):

    python linkedin_posts.py Basic_LinkedInDataExport.zip
    python linkedin_posts.py Shares.csv --out out --start-number 33
    python linkedin_posts.py linkedin-posts.json --compare-with ..

Output (in --out, by default ./out, which git ignores):

    001.20240315.md ...   one file per post, the first line is its title
    posts.json            everything, with dates and links, for your own scripts
    report.md             list of posts, and which ones are already on the blog
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


@dataclass
class Post:
    date: datetime            # when it was published (UTC)
    text: str                 # the post text, cleaned
    url: str = ""             # link to the post on LinkedIn
    shared_url: str = ""      # link the post shared, if any
    media: list[str] = field(default_factory=list)
    is_repost: bool = False
    source: str = ""          # "export" or "extension"


# ---------------------------------------------------------------- text cleanup

# Shares.csv writes a hashtag as {hashtag|\#|AI}; text copied from the web page
# carries the screen-reader word in front of it: "hashtag#AI", "hasztag#AI".
HASHTAG_EXPORT = re.compile(r"\{hashtag\|\\?#\|([^}]+)\}")
HASHTAG_WEB = re.compile(r"\b(?:hashtag|hasztag)\s*#", re.IGNORECASE)
# Mentions sometimes come as @[Name](urn:li:person:...)
MENTION = re.compile(r"@?\[([^\]]+)\]\(urn:li:[^)]+\)")


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = HASHTAG_EXPORT.sub(lambda m: "#" + m[1], text)
    text = HASHTAG_WEB.sub("#", text)
    text = MENTION.sub(lambda m: m[1], text)
    # A literal \# left over from the export's escaping
    text = text.replace("\\#", "#")
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


# ------------------------------------------------------------- date handling

def activity_date(url_or_urn: str) -> datetime | None:
    """LinkedIn post ids hide their creation time: the top 41 bits of the
    number are milliseconds since 1970. So urn:li:activity:7123... gives a
    date even when the page shows only "3 mo"."""
    m = re.search(r"(?:activity|share|ugcPost)[:-](\d{15,20})", url_or_urn)
    if not m:
        return None
    ms = int(m[1]) >> 22
    try:
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


DATE_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                "%m/%d/%Y %H:%M", "%m/%d/%y, %I:%M %p", "%d %b %Y")


def parse_date(value: str) -> datetime | None:
    value = (value or "").strip().replace(" UTC", "")
    if not value:
        return None
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        d = None
        for fmt in DATE_FORMATS:
            try:
                d = datetime.strptime(value, fmt)
                break
            except ValueError:
                continue
    if d is None:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ readers

def _col(row: dict, *names: str) -> str:
    """Read a column by any of its known names, ignoring case and spaces."""
    norm = {re.sub(r"\W", "", k or "").lower(): v for k, v in row.items()}
    for name in names:
        v = norm.get(re.sub(r"\W", "", name).lower())
        if v:
            return v
    return ""


def read_shares_csv(data: str) -> list[Post]:
    posts = []
    for row in csv.DictReader(io.StringIO(data)):
        url = _col(row, "ShareLink", "Share Link", "Link")
        date = parse_date(_col(row, "Date", "Created", "CreatedAt")) or activity_date(url)
        text = clean_text(_col(row, "ShareCommentary", "Share Commentary", "Commentary", "Text"))
        shared = _col(row, "SharedUrl", "Shared URL", "SharedURL")
        media = _col(row, "MediaUrl", "Media URL", "MediaURL")
        if date is None:
            print(f"! skipped a row without a date: {url or text[:40]}", file=sys.stderr)
            continue
        posts.append(Post(
            date=date, text=text, url=url, shared_url=shared,
            media=[m for m in re.split(r"[\s,]+", media) if m],
            # A share with no own words is a plain repost.
            is_repost=not text, source="export",
        ))
    return posts


def read_extension_json(data: str) -> list[Post]:
    raw = json.loads(data)
    items = raw["posts"] if isinstance(raw, dict) else raw
    posts = []
    for item in items:
        url = item.get("url") or ""
        date = (parse_date(item.get("date") or "")
                or activity_date(item.get("urn") or "") or activity_date(url))
        if date is None:
            print(f"! skipped a post without a date: {url}", file=sys.stderr)
            continue
        posts.append(Post(
            date=date, text=clean_text(item.get("text") or ""), url=url,
            shared_url=item.get("sharedUrl") or "", media=item.get("media") or [],
            # a repost with your own words on top counts as a repost too
            is_repost=bool(item.get("isRepost") or item.get("isQuote")), source="extension",
        ))
    return posts


def load(path: Path) -> list[Post]:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if Path(n).name.lower() == "shares.csv"]
            if not names:
                sys.exit(f"No Shares.csv inside {path.name}. Did you tick 'Posts' "
                         "(or ask for the full archive) when requesting the export?")
            return read_shares_csv(z.read(names[0]).decode("utf-8-sig"))
    data = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        return read_extension_json(data)
    return read_shares_csv(data)


# ------------------------------------------------------------ blog matching

def fingerprint(text: str) -> str:
    """Letters and digits of the first ~120 characters, lowercased, without
    accents and hashtags, so small edits in formatting still match."""
    text = re.sub(r"#\w+", "", text)
    text = re.sub(r"(?:hashtag|hasztag)", "", text, flags=re.IGNORECASE)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if c.isalnum()).lower()
    return text[:120]


BLOG_POST = re.compile(r"^\d+(?:\.\d{8})?(?:\.pl)?\.md$")


def blog_index(folder: Path) -> dict[str, str]:
    index = {}
    for p in folder.glob("*.md"):
        if BLOG_POST.match(p.name):
            fp = fingerprint(p.read_text(encoding="utf-8"))
            if fp:
                index[fp] = p.name
    return index


def find_on_blog(post: Post, index: dict[str, str]) -> str:
    fp = fingerprint(post.text)
    if len(fp) < 30:
        return ""
    for blog_fp, name in index.items():
        n = min(len(fp), len(blog_fp), 80)
        if fp[:n] == blog_fp[:n] or fp[:60] in blog_fp or blog_fp[:60] in fp:
            return name
    return ""


# ------------------------------------------------------------------ writing

def dedupe(posts: list[Post]) -> list[Post]:
    """The same post can come from both sources (with different links), so
    posts are matched by their opening words too. The longer text wins."""
    kept: dict[str, Post] = {}
    for p in posts:
        fp = fingerprint(p.text)
        key = fp[:80] if len(fp) >= 30 else (p.url or f"{p.date.isoformat()} {p.text}")
        if key not in kept or len(p.text) > len(kept[key].text):
            kept[key] = p
    return sorted(kept.values(), key=lambda p: p.date)


def to_markdown(post: Post, with_link: bool) -> str:
    body = post.text
    if post.shared_url and post.shared_url not in body:
        body += f"\n\n{post.shared_url}"
    if with_link and post.url:
        body += f"\n\n[LinkedIn]({post.url})"
    return body.strip() + "\n"


def main(argv: list[str] | None = None) -> int | str:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("source", type=Path, help="export .zip, Shares.csv or the extension's .json")
    ap.add_argument("more", type=Path, nargs="*", help="more sources, merged and de-duplicated")
    ap.add_argument("--out", type=Path, default=HERE / "out")
    ap.add_argument("--start-number", type=int, default=1,
                    help="number of the oldest post (e.g. 33 to continue the blog)")
    ap.add_argument("--include-reposts", action="store_true",
                    help="also write reposts without your own words")
    ap.add_argument("--link", action="store_true",
                    help="end each file with a link to the post on LinkedIn")
    ap.add_argument("--compare-with", type=Path, default=HERE.parent,
                    help="folder with the blog posts (default: the repository root)")
    args = ap.parse_args(argv)

    posts = []
    for src in [args.source, *args.more]:
        if not src.exists():
            return f"File not found: {src}"
        posts += load(src)
    posts = dedupe(posts)
    if not args.include_reposts:
        posts = [p for p in posts if not p.is_repost and p.text]

    args.out.mkdir(parents=True, exist_ok=True)
    index = blog_index(args.compare_with) if args.compare_with.is_dir() else {}
    width = max(3, len(str(args.start_number + len(posts))))

    rows, dump = [], []
    for i, post in enumerate(posts):
        num = args.start_number + i
        name = f"{num:0{width}d}.{post.date:%Y%m%d}.md"
        (args.out / name).write_text(to_markdown(post, args.link), encoding="utf-8")
        on_blog = find_on_blog(post, index)
        first = next((l for l in post.text.splitlines() if l.strip()), "")
        first = first.replace("*", "").replace("|", "\\|")[:70]
        rows.append(f"| {name} | {post.date:%Y-%m-%d} | {first} | {on_blog or '—'} |")
        d = asdict(post)
        d.update(date=post.date.isoformat(), file=name, on_blog=on_blog)
        dump.append(d)

    (args.out / "posts.json").write_text(
        json.dumps(dump, ensure_ascii=False, indent=2), encoding="utf-8")
    missing = sum(1 for d in dump if not d["on_blog"])
    report = [
        "# LinkedIn posts", "",
        f"{len(dump)} posts, {len(dump) - missing} already on the blog, {missing} not yet.", "",
        "| File | Date | First line | On the blog |",
        "|---|---|---|---|", *rows, "",
    ]
    (args.out / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {len(dump)} posts to {args.out} ({missing} not on the blog yet). "
          f"See {args.out / 'report.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
