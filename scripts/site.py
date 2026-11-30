#!/usr/bin/env python3
"""site.py: the checks and generated files that follow from site.yaml.

    python3 scripts/site.py validate        check site.yaml against the repo
    python3 scripts/site.py access          rewrite the generated blocks
    python3 scripts/site.py access --check  fail if the generated blocks are stale
    python3 scripts/site.py leaks DIR       fail if DIR (a built site) shows
                                            protected content outside the
                                            protected sections
    python3 scripts/site.py snippet         print what the server owner adds
                                            to the server repo

site.yaml says who may read each part of the site. The server enforces it in
Caddy, from the snippet this script prints; the build keeps protected pages
out of everything a public visitor can fetch (search index, sitemap, feeds,
navigation) through the cascade this script writes into hugo.toml. The leak
check proves the second part on every build.

Needs Python 3.9 or later and PyYAML (python3 -m pip install pyyaml).
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("site.py: PyYAML is not installed. Install it with: python3 -m pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
SITE_YAML = ROOT / "site.yaml"
HUGO_TOML = ROOT / "hugo.toml"
CMS_CONFIG = ROOT / "static" / "admin" / "config.yml"
CONTENT = ROOT / "content"

BEGIN = "# >>> generated from site.yaml by `make access`; do not edit by hand"
END = "# <<< end of generated block"

NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,40}$")
DOMAIN_RE = re.compile(r"^(?=.{1,200}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")
REPO_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
# Folder names that Hugo, the theme or the CMS already use at the site root.
RESERVED = {"admin", "tags", "categories", "search", "images", "css", "js", "fonts", "files", "lib"}


class Problems(Exception):
    def __init__(self, problems: list[str]):
        super().__init__("\n".join(problems))
        self.problems = problems


# --------------------------------------------------------------------------
# site.yaml


def load_site(path: Path = SITE_YAML) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Problems([f"{path.name} is missing"])
    except yaml.YAMLError as e:
        raise Problems([f"{path.name} is not valid YAML: {e}"])
    if not isinstance(data, dict):
        raise Problems([f"{path.name} must be a mapping of settings"])
    return data


def check_site(site: dict) -> list[str]:
    """Problems with site.yaml on its own, before it is compared with the repo."""
    p: list[str] = []
    allowed = {"slug", "host", "domain", "title", "repo", "branch", "access", "sections", "cms", "patient_information"}
    for key in sorted(set(site) - allowed):
        p.append(f"site.yaml: unknown setting '{key}'")

    def text(key: str) -> str:
        v = site.get(key)
        if not isinstance(v, str) or not v.strip():
            p.append(f"site.yaml: '{key}' is required")
            return ""
        return v

    slug, host, domain, title, repo = (text(k) for k in ("slug", "host", "domain", "title", "repo"))
    if slug and not NAME_RE.match(slug):
        p.append("site.yaml: 'slug' must be lower-case letters, digits and hyphens, starting with a letter")
    if host and not NAME_RE.match(host):
        p.append("site.yaml: 'host' must be one lower-case label, such as 'regional'")
    if domain and not DOMAIN_RE.match(domain):
        p.append("site.yaml: 'domain' must be the server's domain, such as 'rch-anaesthesia.org'")
    if title and (len(title) > 80 or any(c in title for c in '"\n\\{}')):
        p.append("site.yaml: 'title' must be one line of at most 80 characters, without quotes, braces or backslashes")
    if repo and not REPO_RE.match(repo):
        p.append("site.yaml: 'repo' must be the GitHub repository as owner/name")
    branch = site.get("branch", "main")
    if not isinstance(branch, str) or not BRANCH_RE.match(branch):
        p.append("site.yaml: 'branch' must be a branch name")

    access = site.get("access")
    if access not in ("public", "protected"):
        p.append("site.yaml: 'access' must be 'public' or 'protected'")

    if not isinstance(site.get("cms"), bool):
        p.append("site.yaml: 'cms' must be true or false")

    pi = site.get("patient_information")
    if not isinstance(pi, bool):
        p.append("site.yaml: 'patient_information' must be true or false")
    elif pi:
        p.append(
            "site.yaml: 'patient_information' is true. A site that could identify a patient needs the "
            "safeguards in the server's compliance pack (Australian hosting, two-factor sign-in, encryption "
            "at rest) before it is built. Do not publish it: contact the server owner, who decides whether "
            "and how the site can go ahead."
        )

    sections = site.get("sections")
    if not isinstance(sections, list):
        p.append("site.yaml: 'sections' must be a list, with one entry for each folder under content/")
        sections = []
    seen: set[str] = set()
    for i, s in enumerate(sections, 1):
        where = f"site.yaml: section {i}"
        if not isinstance(s, dict):
            p.append(f"{where} must be a mapping with path, access and reason")
            continue
        for key in sorted(set(s) - {"path", "access", "reason"}):
            p.append(f"{where}: unknown setting '{key}'")
        path = s.get("path")
        if not isinstance(path, str) or not NAME_RE.match(path):
            p.append(f"{where}: 'path' must be one folder name under content/, in lower case, such as 'guidelines'")
            continue
        where = f"site.yaml: section '{path}'"
        if path in seen:
            p.append(f"{where} is listed twice")
        seen.add(path)
        if path in RESERVED:
            p.append(f"{where}: '{path}' is used by the theme or the content editor; choose another folder name")
        if s.get("access") not in ("public", "protected"):
            p.append(f"{where}: 'access' must be 'public' or 'protected'")
        reason = s.get("reason")
        if not isinstance(reason, str) or len(reason.strip()) < 10 or "\n" in reason.strip():
            p.append(f"{where}: 'reason' must be one sentence saying who reads the section and why it has this access")
        elif any(c in reason for c in "{}\\\"#"):
            p.append(f"{where}: 'reason' must not contain braces, quotes, backslashes or '#'")
        if access == "protected" and s.get("access") == "public":
            p.append(
                f"{where} is public, but the whole site is protected. Make the site public "
                "(access: public) and mark each section that needs sign-in as protected."
            )
    return p


def protected_paths(site: dict) -> list[str]:
    """Top-level folders a public visitor must never see into."""
    if site.get("access") == "protected":
        return []  # the whole site is gated; nothing is public to leak into
    return [s["path"] for s in site.get("sections", []) if s.get("access") == "protected"]


def is_mixed(site: dict) -> bool:
    return site.get("access") == "public" and bool(protected_paths(site))


def site_url(site: dict) -> str:
    return f"https://{site['host']}.{site['domain']}/"


# --------------------------------------------------------------------------
# Generated blocks


def hugo_block(site: dict) -> str:
    lines = [
        BEGIN,
        "# The site's address and name come from site.yaml. On a public site with",
        "# protected sections, the cascade keeps each protected section out of the",
        "# search index, the sitemap, the feeds, the site-wide page lists and the",
        "# navigation that public pages show, and asks search engines not to index",
        "# it. The server's Caddy rules decide who may read it.",
        f"baseURL = {json.dumps(site_url(site))}",
        f"title = {json.dumps(site['title'])}",
    ]
    paths = protected_paths(site)
    if paths:
        lines.append("cascade = [")
        for path in paths:
            lines.append(
                "  { target = { path = "
                + json.dumps("{/" + path + ",/" + path + "/**}")
                + ' }, build = { list = "local" }, sitemap = { disable = true },'
                + " params = { excludeSearch = true, noindex = true } },"
            )
            lines.append(
                "  { target = { path = " + json.dumps("/" + path) + " }, params = { sidebar = { exclude = true } } },"
            )
        lines.append("]")
        lines.append("# Tag and category pages list every page that carries the term, local")
        lines.append("# pages included, so a site with protected sections has none.")
        lines.append('disableKinds = ["taxonomy", "term"]')
    lines.append(END)
    return "\n".join(lines) + "\n"


def cms_block(site: dict) -> str:
    broker = f"https://cms-auth.{site['domain']}"
    return "\n".join(
        [
            BEGIN,
            "# Editors sign in through the server's sign-in gateway. The cms-auth broker",
            "# commits each change to GitHub in the editor's name, so editors need no",
            "# GitHub account, and admits only people who hold this site's role in the",
            "# CMS app on the gateway.",
            "backend:",
            "  name: github",
            f"  repo: {site['repo']}",
            f"  branch: {site.get('branch', 'main')}",
            f"  base_url: {broker}",
            f"  api_root: {broker}/api",
            "  auth_methods: [oauth]",
            f"site_url: {site_url(site).rstrip('/')}",
            f"display_url: {site_url(site).rstrip('/')}",
            END,
        ]
    ) + "\n"


def replace_block(text: str, block: str, name: str) -> str:
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise Problems([f"{name} must contain the generated block exactly once (run: make access)"])
    start = text.index(BEGIN)
    end = text.index(END) + len(END)
    if end < len(text) and text[end] == "\n":
        end += 1
    return text[:start] + block + text[end:]


def generated_files(site: dict) -> dict[Path, str]:
    out = {HUGO_TOML: replace_block(HUGO_TOML.read_text(encoding="utf-8"), hugo_block(site), "hugo.toml")}
    if site.get("cms") and CMS_CONFIG.exists():
        out[CMS_CONFIG] = replace_block(CMS_CONFIG.read_text(encoding="utf-8"), cms_block(site), "static/admin/config.yml")
    return out


# --------------------------------------------------------------------------
# validate


def check_repo(site: dict) -> list[str]:
    """Problems found by comparing site.yaml with the repository."""
    p: list[str] = []
    listed = {s.get("path") for s in site.get("sections", []) if isinstance(s, dict)}
    folders = sorted(d.name for d in CONTENT.iterdir() if d.is_dir()) if CONTENT.is_dir() else []
    for f in folders:
        if f not in listed:
            p.append(
                f"content/{f}/ is not listed in site.yaml. Add it under 'sections' with its access and a reason."
            )
    for path in sorted(x for x in listed if isinstance(x, str)):
        if not (CONTENT / path).is_dir():
            p.append(f"site.yaml lists section '{path}', but content/{path}/ does not exist")
        elif not (CONTENT / path / "_index.md").is_file():
            p.append(f"content/{path}/_index.md is missing; every section needs a landing page")

    # site.yaml alone decides the address, the name and the cascade.
    hugo = HUGO_TOML.read_text(encoding="utf-8") if HUGO_TOML.exists() else ""
    head, _, tail = hugo.partition(END)
    for key in ("baseURL", "title", "cascade", "disableKinds"):
        if re.search(rf"(?m)^\s*{key}\s*=", tail):
            p.append(f"hugo.toml sets '{key}' outside the generated block; site.yaml decides it")
    if re.search(r"(?m)^\s*\[\[?cascade", hugo):
        p.append("hugo.toml has a [cascade] table; the generated block holds the only cascade")

    # Pages are Markdown and shortcodes. On a public site with protected
    # sections, a protected page may not undo the cascade from its own front
    # matter, and carries no terms (term pages are disabled there).
    mixed = is_mixed(site)
    guarded = set(protected_paths(site))
    for f in sorted(CONTENT.rglob("*.md")) if CONTENT.is_dir() else []:
        rel = f.relative_to(ROOT)
        meta, body = _front(f.read_text(encoding="utf-8", errors="replace"))
        for pattern, what in (
            (r"(?i)<script\b", "a <script> element"),
            (r"(?i)<style\b", "a <style> element"),
            (r"(?i)<iframe\b", "an embedded page (<iframe>)"),
            (r"(?i)<[a-z][^>]*\sstyle\s*=", "a style= attribute"),
            (r"(?i)<[a-z][^>]*\son[a-z]+\s*=", "an on...= event attribute"),
        ):
            if re.search(pattern, body):
                p.append(f"{rel} contains {what}; pages are plain Markdown and the theme's shortcodes")
        parts = f.relative_to(CONTENT).parts
        if mixed and len(parts) > 1 and parts[0] in guarded:
            for key in ("tags", "categories"):
                if meta.get(key):
                    p.append(f"{rel} is protected and carries {key}; remove them")
            for key in ("build", "sitemap", "excludeSearch", "noindex", "sidebar", "url", "aliases", "cascade"):
                if key in meta:
                    p.append(f"{rel} sets '{key}' in its front matter; on a protected page hugo.toml decides it")

    cms = site.get("cms")
    admin = ROOT / "static" / "admin"
    if cms is True:
        if not CMS_CONFIG.is_file():
            p.append("cms is true, but static/admin/config.yml is missing")
        else:
            p.extend(check_cms(site))
    elif cms is False and admin.exists():
        p.append("cms is false, but static/admin/ exists. Remove it, or set cms: true.")

    for f in sorted(ROOT.rglob("*")):
        rel = f.relative_to(ROOT)
        if not rel.parts or not (rel.parts[0] in {"layouts", "content", "static", "assets"} or str(rel) == "hugo.toml"):
            continue
        if f.is_file() and f.suffix in {".html", ".md", ".js", ".css", ".toml", ".yml", ".yaml"}:
            if rel.parts[:2] == ("static", "admin") and f.name.startswith("decap-cms"):
                continue
            body = f.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"""(?:src|href)\s*=\s*["']?(https?:)?//(?!localhost)([^/"' >]+)[^"' >]*\.(?:js|mjs|css)\b""", body):
                p.append(f"{rel}: loads a script or style sheet from {m.group(2)}; vendor it instead")
            if re.search(r"\b(?:resources\.GetRemote|getJSON|getCSV)\b", body) and rel.parts[0] == "layouts":
                p.append(f"{rel}: fetches from the network at build time; vendor the file instead")
    return p


def check_cms(site: dict) -> list[str]:
    p: list[str] = []
    try:
        cfg = yaml.safe_load(CMS_CONFIG.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        return [f"static/admin/config.yml is not valid YAML: {e}"]
    if not isinstance(cfg, dict):
        return ["static/admin/config.yml must be a mapping"]
    backend = cfg.get("backend") or {}
    if backend.get("repo") != site.get("repo"):
        p.append("static/admin/config.yml names a different repository from site.yaml (run: make access)")
    folders = []
    for c in cfg.get("collections") or []:
        if isinstance(c, dict) and isinstance(c.get("folder"), str):
            folders.append(c["folder"].strip("/"))
    for s in site.get("sections", []):
        if isinstance(s, dict) and isinstance(s.get("path"), str):
            if f"content/{s['path']}" not in folders:
                p.append(
                    f"static/admin/config.yml has no collection for content/{s['path']}; "
                    "copy an existing collection and change its name, label and folder"
                )
    if is_mixed(site):
        for c in cfg.get("collections") or []:
            if not isinstance(c, dict):
                continue
            folder = str(c.get("folder", "")).strip("/")
            if any(folder == f"content/{x}" for x in protected_paths(site)):
                names = {f.get("name") for f in c.get("fields") or [] if isinstance(f, dict)}
                if names & {"tags", "categories"}:
                    p.append(f"static/admin/config.yml: the protected collection for {folder} offers tags; remove the field")
    return p


def cmd_validate() -> int:
    site = load_site()
    problems = check_site(site)
    if not problems:
        problems = check_repo(site)
        try:
            for path, want in generated_files(site).items():
                if path.read_text(encoding="utf-8") != want:
                    problems.append(f"{path.relative_to(ROOT)} is out of date with site.yaml (run: make access)")
        except Problems as e:
            problems.extend(e.problems)
    if problems:
        print("site.yaml and the repository do not agree:", file=sys.stderr)
        for x in problems:
            print(f"  - {x}", file=sys.stderr)
        return 1
    kind = "public with protected sections" if is_mixed(site) else site["access"]
    print(f"site.yaml is valid: {site['title']} at {site_url(site)} ({kind}).")
    return 0


def cmd_access(check: bool) -> int:
    site = load_site()
    problems = check_site(site)
    if problems:
        for x in problems:
            print(f"  - {x}", file=sys.stderr)
        return 1
    stale = []
    for path, want in generated_files(site).items():
        if path.read_text(encoding="utf-8") != want:
            stale.append(path)
            if not check:
                path.write_text(want, encoding="utf-8")
    for path in stale:
        verb = "is out of date" if check else "was rewritten"
        print(f"{path.relative_to(ROOT)} {verb}.", file=sys.stderr if check else sys.stdout)
    return 1 if (check and stale) else 0


# --------------------------------------------------------------------------
# Leak check


TEXT_SUFFIXES = {".html", ".xml", ".json", ".txt", ".js", ".webmanifest", ".css"}
FRONT_RE = re.compile(r"\A(?:---\s*\n(.*?)\n---|\+\+\+\s*\n(.*?)\n\+\+\+)\s*\n?", re.S)
WORD_RE = re.compile(r"^[A-Za-z][A-Za-z'’-]*[A-Za-z]$|^[A-Za-z]$|^\d+$")


def _front(text: str) -> tuple[dict, str]:
    m = FRONT_RE.match(text)
    if not m:
        return {}, text
    body = text[m.end():]
    if m.group(1) is not None:
        try:
            meta = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError:
            meta = {}
    else:
        meta = {}
        for line in m.group(2).splitlines():
            mm = re.match(r'^\s*title\s*=\s*"(.*)"\s*$', line)
            if mm:
                meta["title"] = mm.group(1)
    return (meta if isinstance(meta, dict) else {}), body


def _phrases(body: str, want: int = 3, run: int = 7) -> list[str]:
    """Runs of plain words from the page's prose. Markdown emphasis, links and
    shortcodes break a run, so each phrase is text that the rendered page
    shows exactly as written."""
    body = re.sub(r"\{\{[<%].*?[>%]\}\}", "\n", body, flags=re.S)
    body = re.sub(r"```.*?```", "\n", body, flags=re.S)
    out: list[str] = []
    for line in body.splitlines():
        line = re.sub(r"^\s*(?:#+|>+|[-*+]|\d+\.)\s+", "", line)
        current: list[str] = []

        def flush() -> None:
            if len(current) >= run:
                out.append(" ".join(current))
            current.clear()

        for tok in line.split():
            core = tok.rstrip(",.;:!?")
            if WORD_RE.match(core):
                current.append(core)
                if core != tok:
                    flush()
            else:
                flush()
        flush()
        if len(out) >= want:
            break
    return out[:want]


def _normalise(s: str) -> str:
    s = s.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\u0026", "&").replace("\\/", "/")
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = s.replace("’", "'").replace("\\n", " ")
    return re.sub(r"\s+", " ", s).lower()


def protected_pages(site: dict) -> list[dict]:
    """Every protected content file, with what the leak check looks for."""
    pages = []
    for path in protected_paths(site):
        base = CONTENT / path
        for f in sorted(base.rglob("*.md")):
            rel = f.relative_to(CONTENT)
            meta, body = _front(f.read_text(encoding="utf-8", errors="replace"))
            parts = list(rel.parts)
            if parts[-1] in ("index.md", "_index.md"):
                parts = parts[:-1]
            else:
                parts[-1] = parts[-1][:-3]
            slug_url = "/" + "/".join(parts) + "/"
            url = meta.get("url") if isinstance(meta.get("url"), str) else slug_url
            pages.append(
                {
                    "file": str(rel),
                    "root": f.name == "_index.md" and len(rel.parts) == 2,
                    "url": url if url.endswith("/") else url + "/",
                    "title": str(meta.get("title") or "").strip(),
                    "phrases": _phrases(body),
                }
            )
    return pages


def cmd_leaks(build: Path) -> int:
    site = load_site()
    if check_site(site):
        print("site.leaks: site.yaml is not valid; run make check first", file=sys.stderr)
        return 1
    if not build.is_dir() or not (build / "index.html").is_file():
        print(f"site.leaks: {build} does not look like a built site (no index.html)", file=sys.stderr)
        return 1
    paths = protected_paths(site)
    if not paths:
        print("Leak check: " + ("every page needs sign-in" if site["access"] == "protected" else "every page is public") + ", so no page can leak.")
        return 0
    pages = protected_pages(site)
    roots = {f"/{p}/" for p in paths}

    def inside(rel: str) -> bool:
        return any(rel == p or rel.startswith(p + "/") for p in paths)

    public_files = []
    for f in sorted(build.rglob("*")):
        if not f.is_file() or f.suffix not in TEXT_SUFFIXES:
            continue
        rel = f.relative_to(build).as_posix()
        if inside(rel.split("/", 1)[0]) or rel.startswith("admin/"):
            continue
        raw = f.read_text(encoding="utf-8", errors="replace")
        public_files.append((rel, raw, _normalise(raw)))

    findings: list[str] = []
    for page in pages:
        needles = []
        if not page["root"]:
            # The section's own landing page is the door to it: its address
            # and title may appear on public pages. Nothing below it may.
            needles.append(("address", page["url"], False))
            t = page["title"]
            if len(t) >= 12 or len(t.split()) >= 3:
                needles.append(("title", t, True))
        for ph in page["phrases"]:
            needles.append(("text", ph, True))
        for kind, needle, textual in needles:
            n = _normalise(needle) if textual else needle
            if n in roots:
                continue
            for rel, raw, norm in public_files:
                hay = norm if textual else raw
                if textual:
                    hit = n in hay
                else:
                    # An address must appear as a link target or a JSON key,
                    # not as part of a longer word.
                    hit = re.search(r"""(?:["'/(=]|https?://[^/"'\s]+)""" + re.escape(n), raw) is not None
                if hit:
                    findings.append(f"{rel} shows the {kind} of {page['file']}: {needle!r}")
                    break
    if findings:
        print("Protected content appears in files that anyone can fetch:", file=sys.stderr)
        for x in findings:
            print(f"  - {x}", file=sys.stderr)
        print(
            "Remove the link or text from the public page, or move the page into a public section. "
            "Public pages may link only to a protected section's landing page, such as /"
            + paths[0]
            + "/.",
            file=sys.stderr,
        )
        return 1
    n_phr = sum(len(p["phrases"]) for p in pages)
    print(
        f"Leak check: {len(pages)} protected pages ({n_phr} passages of text) do not appear in any of "
        f"{len(public_files)} public files."
    )
    return 0


# --------------------------------------------------------------------------
# Server snippet


def caddy_block(site: dict) -> str:
    slug, title = site["slug"], site["title"]
    root = f"/srv/www/{slug}"
    paths = protected_paths(site)
    gated = site["access"] == "protected" or bool(paths) or site["cms"]
    # Every app needs a guard for its User role. On a site that is public in
    # full, the content editor is the only guarded path, so it takes the User
    # role and the site declares no Editor role.
    editor_role = "editor" if (site["access"] == "protected" or paths) else "user"
    lines = [
        f"# {title} ({site['repo']}, publish_dir \"{slug}\"), built by the orchestrator.",
        "# Written by scripts/site.py snippet in that repo from its site.yaml; change",
        "# the site's access there and paste the new block, rather than editing here.",
    ]
    if site["access"] == "protected":
        lines.append("# The whole site needs the site's User role.")
    elif paths:
        lines.append("# Public, apart from these sections, which need the site's User role:")
        for s in site.get("sections", []):
            if s["access"] == "protected":
                lines.append(f"#   /{s['path']}/: {s['reason']}")
    else:
        lines.append("# The whole site is public.")
    if site["cms"]:
        role = "Editor" if (site["access"] == "protected" or paths) else "User"
        lines.append(f"# /admin is the content editor, for holders of the site's {role} role.")
    lines.append("# (Keep comments free of curly braces -- the render step counts braces.)")
    if gated:
        lines.append(f"# scaffold-app: {slug}")
        lines.append(f'# scaffold-app-label: "{title}"')
        if site["cms"] and editor_role == "editor":
            lines.append('# scaffold-roles: editor "Editor"')
    else:
        lines.append(f"# scaffold-lint: public -- {title} is public in full, with no content editor")
    lines.append(f"{site['host']}.{{$DOMAIN}} {{")
    lines.append(f"\timport error_pages {root}")
    lines.append(f"\troot * {root}")
    if not gated:
        lines += ["\tfile_server", "}"]
        return "\n".join(lines) + "\n"
    if site["cms"]:
        lines += [
            "",
            "\t# The content editor. Saving a change also needs this site's role in",
            "\t# the CMS app, which the cms-auth broker checks.",
            "\t@editor path /admin /admin/*",
            "\thandle @editor {",
            f'\t\timport role_gate "{slug}" "{editor_role}"',
            "\t\tfile_server",
            "\t}",
        ]
    if site["access"] == "protected":
        lines += ["", "\thandle {", f'\t\timport role_gate "{slug}" "user"', "\t\tfile_server", "\t}"]
    else:
        if paths:
            matcher = " ".join(f"/{p} /{p}/*" for p in paths)
            lines += [
                "",
                f"\t@protected path {matcher}",
                "\thandle @protected {",
                f'\t\timport role_gate "{slug}" "user"',
                "\t\tfile_server",
                "\t}",
            ]
            reason = "public apart from its protected sections, which the build keeps out of public pages"
        else:
            reason = "the site is public; only the content editor needs sign-in"
        lines += ["", "\thandle {", f"\t\t# scaffold-lint: open-path -- /*: {reason}", "\t\tfile_server", "\t}"]
    lines.append("}")
    return "\n".join(lines) + "\n"


def secret_env(site: dict) -> str:
    return re.sub(r"[^A-Z0-9]", "_", site["slug"].upper()) + "_WEBHOOK_SECRET"


def sites_yaml_entry(site: dict) -> str:
    return "\n".join(
        [
            f"  # {site['title']} at {site_url(site)} (access in the site's site.yaml).",
            f"  - slug: {site['slug']}",
            f"    repo: https://github.com/{site['repo']}.git",
            f"    branch: {site.get('branch', 'main')}",
            f"    publish_dir: {site['slug']}",
            "    hugo_env: production",
            "    auth:",
            "      token_env: SITES_GIT_TOKEN",
            "    webhook:",
            "      provider: github",
            f"      secret_env: {secret_env(site)}",
        ]
    ) + "\n"


def cmd_snippet() -> int:
    site = load_site()
    problems = check_site(site)
    if problems:
        for x in problems:
            print(f"  - {x}", file=sys.stderr)
        return 1
    slug, d = site["slug"], site["domain"]
    out = []
    out.append(f"What the server owner adds for {site['title']} ({site_url(site)})")
    out.append("=" * 72)
    out.append("")
    out.append("1. apps/orchestrator/sites.yaml, under 'sites:'")
    out.append("")
    out.append(sites_yaml_entry(site))
    out.append(f"2. The orchestrator's secrets: {secret_env(site)}=<openssl rand -hex 32>")
    out.append("")
    out.append(f"3. A webhook on github.com/{site['repo']} (Settings, Webhooks, Add webhook):")
    out.append(f"   Payload URL   https://hooks.{d}/webhook/{slug}")
    out.append("   Content type  application/json")
    out.append(f"   Secret        the value of {secret_env(site)}")
    out.append("   Events        Just the push event")
    out.append("")
    out.append("4. apps/orchestrator/orchestrator.caddy, a new site block")
    out.append("")
    out.append(caddy_block(site))
    if site["cms"]:
        out.append("5. The content editor, in the cms-auth broker's settings and route:")
        out.append(f"   ALLOWED_REPOS    add {site['repo']}")
        out.append(f"   ALLOWED_ORIGINS  add {site_url(site).rstrip('/')}")
        out.append(f"   REPO_ROLES       add {site['repo']}={slug}")
        out.append("   apps/cms-auth/cms-auth.caddy, the scaffold-roles marker gains:")
        out.append(f'                    {slug} "{site["title"]} editor"')
        out.append(f"   and the cms-auth GitHub App is installed on {site['repo']}.")
        out.append("")
        n = 6
    else:
        n = 5
    out.append(f"{n}. Re-render and commit: bash scaffold/docker/render-caddy-routes.sh && git add -A")
    out.append("")
    out.append(f"{n + 1}. On the gateway's admin pages, once deployed:")
    if site["access"] == "protected" or protected_paths(site):
        out.append(f"   - give the {site['title']} app's User role to the people who read the protected pages;")
    if site["cms"]:
        role = "Editor" if (site["access"] == "protected" or protected_paths(site)) else "User"
        out.append(f"   - give each editor the {site['title']} app's {role} role, and the role")
        out.append(f"     '{site['title']} editor' in the CMS app.")
    print("\n".join(out))
    return 0


# --------------------------------------------------------------------------


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "validate" and not rest:
            return cmd_validate()
        if cmd == "access" and rest in ([], ["--check"]):
            return cmd_access(rest == ["--check"])
        if cmd == "leaks" and len(rest) == 1:
            return cmd_leaks(Path(rest[0]))
        if cmd == "snippet" and not rest:
            return cmd_snippet()
    except Problems as e:
        for x in e.problems:
            print(f"  - {x}", file=sys.stderr)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
