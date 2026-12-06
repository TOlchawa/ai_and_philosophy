#!/usr/bin/env python3
"""Check the olchawa.net nginx config from the repo before olchawa-sync installs it.

Usage: check-nginx.py FILE   (exit 0 = ok, exit 1 = rejected, reasons on stderr)

nginx runs its master process as root, so a site file can do more than serve pages:
write log files anywhere, read any certificate, take traffic of other sites on this
server (memoritta.com and others). This check allows only the directives this site
needs, with paths and names fixed to olchawa.net. Anything else is rejected and
must be applied by hand. `nginx -t` runs after this check, as a second test.
"""
import re
import sys

SITE_NAMES = {"olchawa.net", "www.olchawa.net"}
LISTEN_OK = {
    ("80",), ("[::]:80",),
    ("443", "ssl"), ("[::]:443", "ssl"),
    ("443", "ssl", "http2"), ("[::]:443", "ssl", "http2"),
}
# Directives with any arguments.
FREE = {
    "index", "error_page", "if", "return", "add_header", "server_tokens", "location",
    "try_files", "deny", "allow", "auth_basic", "expires", "charset", "default_type",
    "gzip", "gzip_types", "gzip_vary", "etag", "http2",
}
# Directives whose first argument must match a fixed pattern.
PATHS = {
    "root": r"/var/www/olchawa\.net/?",
    "alias": r"/var/www/olchawa-stats/",
    "access_log": r"/var/log/nginx/olchawa\.net\.access\.log|off",
    "error_log": r"/var/log/nginx/olchawa\.net\.error\.log",
    "auth_basic_user_file": r"/etc/nginx/olchawa-stats\.htpasswd",
    "ssl_certificate": r"/etc/letsencrypt/live/olchawa\.net/fullchain\.pem",
    "ssl_certificate_key": r"/etc/letsencrypt/live/olchawa\.net/privkey\.pem",
    "ssl_dhparam": r"/etc/letsencrypt/ssl-dhparams\.pem",
    "include": r"/etc/letsencrypt/options-ssl-nginx\.conf",
}
# access_log may name a format; only the built-in one, no own log_format.
ACCESS_LOG_EXTRA = {"combined"}


def tokens(text):
    """Split nginx config into (token, line) pairs. Braces and ';' are own tokens."""
    i, line, n = 0, 1, len(text)
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif c in "{};":
            yield c, line
            i += 1
        elif c in "\"'":
            j, buf = i + 1, []
            while j < n and text[j] != c:
                if text[j] == "\\" and j + 1 < n:
                    j += 1
                if text[j] == "\n":
                    line += 1
                buf.append(text[j])
                j += 1
            if j >= n:
                raise ValueError(f"line {line}: quote not closed")
            yield "".join(buf), line
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in "{};#\"'":
                j += 1
            yield text[i:j], line
            i = j


def parse(toks, depth=0):
    """Return a list of (name, args, children or None, line)."""
    out = []
    words = []
    for tok, line in toks:
        if tok == ";":
            if not words:
                raise ValueError(f"line {line}: empty statement")
            out.append((words[0][0], [w for w, _ in words[1:]], None, words[0][1]))
            words = []
        elif tok == "{":
            if not words:
                raise ValueError(f"line {line}: block without a name")
            out.append((words[0][0], [w for w, _ in words[1:]], parse(toks, depth + 1), words[0][1]))
            words = []
        elif tok == "}":
            if depth == 0:
                raise ValueError(f"line {line}: '}}' without '{{'")
            if words:
                raise ValueError(f"line {line}: missing ';'")
            return out
        else:
            words.append((tok, line))
    if depth or words:
        raise ValueError("unexpected end of file (missing '}' or ';')")
    return out


def check(stmts, errors, inside):
    for name, args, children, line in stmts:
        where = f"line {line}: {name}"
        if inside is None:
            if name != "server" or children is None:
                errors.append(f"{where}: only 'server {{ ... }}' blocks allowed at top level")
                continue
        elif name == "server":
            errors.append(f"{where}: nested server block")
            continue
        elif name == "listen":
            if tuple(args) not in LISTEN_OK:
                errors.append(f"{where} {' '.join(args)}: not allowed (no default_server, only 80/443)")
        elif name == "server_name":
            bad = [a for a in args if a not in SITE_NAMES]
            if bad or not args:
                errors.append(f"{where}: only {sorted(SITE_NAMES)} allowed, got {args}")
        elif name in PATHS:
            if not args or not re.fullmatch(PATHS[name], args[0]):
                errors.append(f"{where}: path {args[:1]} not allowed")
            extra = args[1:]
            if name == "access_log" and set(extra) <= ACCESS_LOG_EXTRA:
                extra = []
            if extra:
                errors.append(f"{where}: extra arguments {extra} not allowed")
        elif name not in FREE:
            errors.append(f"{where}: directive not allowed here (apply by hand if needed)")
        if children is not None:
            if name not in ("server", "location", "if"):
                errors.append(f"{where}: block not allowed")
            check(children, errors, name)


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: check-nginx.py FILE")
    try:
        text = open(sys.argv[1], encoding="utf-8").read()
        stmts = parse(tokens(text))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print(f"check-nginx: {e}", file=sys.stderr)
        sys.exit(1)
    errors = []
    check(stmts, errors, None)
    if not stmts:
        errors.append("empty config")
    for e in errors:
        print(f"check-nginx: {e}", file=sys.stderr)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
