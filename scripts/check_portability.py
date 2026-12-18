#!/usr/bin/env python3
"""Portability lint: is every skill safe to extract, share or publish?

Checks
  1. SKILL.md frontmatter: `name` equals the folder name; `description` present and <= 1024 characters.
  2. Commands in SKILL.md that call a script (`python scripts/x.py`, `python <skills>/other/scripts/y.py`, `engine/z.py`) point to a file that exists.
  3. No private or machine-specific data in any text file: e-mail addresses, absolute user paths (C:/..., /Users/..., /home/...), channel IDs (UC + 22 chars),
     API-key shapes, and committed `.env` files.
  4. Optional local deny-list: scripts/.private-terms.txt (one regex per line, git-ignored) for names and ids you must never publish.

  python scripts/check_portability.py            # exit 1 on any finding
  python scripts/check_portability.py --quiet
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import REPO, frontmatter, skills  # noqa: E402

TEXT = {".md", ".py", ".json", ".js", ".cjs", ".html", ".sh", ".txt", ".yml", ".yaml", ".toml", ".example"}
SKIP_DIRS = {".git", "vendor", "node_modules", "__pycache__", ".pytest_cache"}
SELF = {"check_portability.py", ".private-terms.txt"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
OK_EMAIL = re.compile(r"(@example\.(com|org)|noreply@anthropic\.com|@users\.noreply\.github\.com|@2x|@fontsource|@types/|@latest|@\d)")
PATTERNS = [
    ("absolute path", re.compile(r"(?:\b[A-Za-z]:[\\/](?:Users|agtech|Program)[\\/]|/Users/[\w.-]+/|/home/[\w.-]+/)")),
    ("channel id", re.compile(r"\bUC[\w-]{22}\b")),
    ("API key shape", re.compile(r"\b(?:AIza[\w-]{35}|sk-[A-Za-z0-9]{32,}|xi-api-key:\s*\w{20,})")),
]
# channel-id placeholders used on purpose in examples
ALLOW = {"UCxxxxxxxxxxxxxxxxxxxxxx"}


def files():
    for p in REPO.rglob("*"):
        if p.is_file() and not (set(p.relative_to(REPO).parts) & SKIP_DIRS) and p.name not in SELF:
            yield p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    bad = []

    # 1 + 2: skills
    sdirs = {s.name: s for _, s in skills()}
    for name, s in sdirs.items():
        fm = frontmatter(s / "SKILL.md")
        if fm.get("name") != name:
            bad.append((f"{name}/SKILL.md", f"frontmatter name {fm.get('name')!r} != folder {name!r}"))
        d = fm.get("description", "")
        if not d or len(d) > 1024:
            bad.append((f"{name}/SKILL.md", f"description missing or too long ({len(d)} chars; max 1024)"))
        text = (s / "SKILL.md").read_text(encoding="utf-8")
        for m in re.finditer(r"python\s+(?:<skills>/([\w-]+)/)?((?:scripts|engine|hooks|collage-kit)/[\w./-]+\.(?:py|js|cjs|sh))", text):
            owner = sdirs.get(m.group(1) or name)
            if owner is None or not (owner / m.group(2)).exists():
                bad.append((f"{name}/SKILL.md", f"references a missing script: {m.group(0)}"))

    # 3 + 4: private data
    deny = []
    pf = REPO / "scripts" / ".private-terms.txt"
    if pf.exists():
        deny = [re.compile(l.strip(), re.I) for l in pf.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    for p in files():
        rel = p.relative_to(REPO).as_posix()
        if p.name == ".env" or p.name.endswith(".env"):
            bad.append((rel, "an .env file must never be committed"))
            continue
        if p.suffix.lower() not in TEXT and p.name not in {".gitignore", ".env.example"}:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            for e in EMAIL.findall(line):
                if not OK_EMAIL.search(e) and not re.search(r"\.(png|jpg|js|css|py)$", e):
                    bad.append((f"{rel}:{line_no}", f"e-mail address: {e}"))
            for label, rx in PATTERNS:
                for m in rx.finditer(line):
                    if m.group(0) not in ALLOW:
                        bad.append((f"{rel}:{line_no}", f"{label}: {m.group(0)[:40]}"))
            for rx in deny:
                if rx.search(line):
                    bad.append((f"{rel}:{line_no}", f"private term (deny-list): /{rx.pattern}/"))
    if not a.quiet:
        for where, why in bad:
            print(f"{where}: {why}")
    print(f"portability: {len(sdirs)} skills checked, {len(bad)} finding(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
