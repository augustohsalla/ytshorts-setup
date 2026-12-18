"""Shared helpers for the repo scripts (standard library only)."""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLUGINS = REPO / "plugins"


def registry():
    return json.loads((PLUGINS / "REGISTRY.json").read_text(encoding="utf-8"))["plugins"]


def frontmatter(path):
    """Tiny YAML-frontmatter reader: only `key: value` lines (values may be quoted)."""
    text = Path(path).read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    out = {}
    if not m:
        return out
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and re.match(r"^[A-Za-z_-]+$", k.strip()):
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            out[k.strip()] = v
    return out


def skills(plugin=None):
    """Yield (plugin, skill_dir) for every skill folder (one with a SKILL.md)."""
    for p in sorted(PLUGINS.iterdir()):
        if not p.is_dir() or (plugin and p.name != plugin):
            continue
        sd = p / "skills"
        if sd.is_dir():
            for s in sorted(sd.iterdir()):
                if (s / "SKILL.md").exists():
                    yield p.name, s
