#!/usr/bin/env python3
"""Install the skills into a project for the agent you use.

The skills are plain folders (SKILL.md + scripts/references/assets), so any agent that reads Markdown instructions can use them.
This script copies (or links) them to the folder that agent reads, and adds one agent-neutral entry block to AGENTS.md.

  python scripts/install.py --agent claude  --dest ~/my-channels            # -> .claude/skills/<skill>/
  python scripts/install.py --agent codex   --dest ~/my-channels            # -> .agents/skills/<skill>/
  python scripts/install.py --agent gemini  --dest ~/my-channels            # Antigravity / Gemini CLI -> .agents/skills/<skill>/
  python scripts/install.py --agent generic --dest ~/my-channels --skills-dir tools/skills
  python scripts/install.py --agent claude --plugins shorts-integrity,agent-handoff --dest ~/my-channels
  python scripts/install.py --list

Claude Code can also install each plugin from the marketplace (nothing is copied by hand):
  /plugin marketplace add <path-or-github-user/repo>      then      /plugin install shorts-integrity@ytshorts-setup
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import REPO, registry, skills  # noqa: E402

DEFAULT_DIR = {"claude": ".claude/skills", "codex": ".agents/skills", "gemini": ".agents/skills", "cursor": ".agents/skills", "generic": ".agents/skills"}
BEGIN, END = "<!-- ytshorts-setup:begin -->", "<!-- ytshorts-setup:end -->"


def entry_block(skills_dir):
    return f"""{BEGIN}
## YT Shorts setup
- Skills are installed in `{skills_dir}/` (each folder has a `SKILL.md`). `<skills>` in their instructions means that folder.
- Workspace rules live in `CONTEXT.md`; read it before any task. Workspace data: `channels/`, `runs/`, `brand/`. Run scripts from this folder.
- `knowledge/` holds the decision log and the Shorts/long-video standards the skills refer to.
- Hard rules: never publish without the owner's approval; never print or commit `.env`; no spending unless `CONTEXT.md` lists it;
  fact-check before any voice or render.
{END}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", choices=sorted(DEFAULT_DIR), default="generic")
    ap.add_argument("--dest", default=".", help="the project (workspace) folder")
    ap.add_argument("--plugins", default="all", help="comma-separated plugin names, or all")
    ap.add_argument("--skills-dir", help="override the folder (relative to --dest)")
    ap.add_argument("--link", action="store_true", help="symlink instead of copy (may need privileges on Windows)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    reg = registry()
    if a.list:
        for n, v in reg.items():
            print(f"{n:20s} {v['tier']:16s} deps: {', '.join(v['depends_on']) or '-'}")
        return
    chosen = list(reg) if a.plugins == "all" else [p.strip() for p in a.plugins.split(",")]
    for p in chosen:
        if p not in reg:
            sys.exit(f"unknown plugin: {p} (see --list)")
        missing = [d for d in reg[p]["depends_on"] if d not in chosen]
        if missing:
            print(f"note: {p} works best with: {', '.join(missing)}")
    dest = Path(a.dest).expanduser().resolve()
    sdir = a.skills_dir or DEFAULT_DIR[a.agent]
    target = dest / sdir
    n = 0
    for plugin, sk in skills():
        if plugin not in chosen:
            continue
        out = target / sk.name
        print(f"{'link' if a.link else 'copy'}  {plugin}/{sk.name}  ->  {out}")
        n += 1
        if a.dry_run:
            continue
        target.mkdir(parents=True, exist_ok=True)
        if out.exists() or out.is_symlink():
            shutil.rmtree(out) if out.is_dir() and not out.is_symlink() else out.unlink()
        if a.link:
            out.symlink_to(sk, target_is_directory=True)
        else:
            shutil.copytree(sk, out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # the skills point to knowledge/*.md (decision log, standards); give the workspace a copy, never overwrite the user's edits
    kdir = Path(__file__).resolve().parent.parent / "knowledge"
    if kdir.is_dir():
        for f in sorted(kdir.glob("*.md")):
            tgt = dest / "knowledge" / f.name
            if tgt.exists():
                continue
            print(f"copy  knowledge/{f.name}  ->  {tgt}")
            if not a.dry_run:
                tgt.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, tgt)
    agents = dest / "AGENTS.md"
    block = entry_block(sdir)
    if not a.dry_run:
        text = agents.read_text(encoding="utf-8") if agents.exists() else "# Agent instructions\n\n"
        if BEGIN in text:
            head, _, rest = text.partition(BEGIN)
            _, _, tail = rest.partition(END)
            text = head + block.rstrip("\n") + tail
        else:
            text = text.rstrip("\n") + "\n\n" + block
        agents.write_text(text, encoding="utf-8")
        if a.agent == "claude" and not (dest / "CLAUDE.md").exists():
            (dest / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    print(f"\n{n} skills -> {target}{' (dry run)' if a.dry_run else ''}")
    print(f"AGENTS.md updated in {dest}")
    print(f"Set <skills> = {target} when you run the scripts (e.g. python {target}/fact-checker/scripts/fact_record.py ...).")


if __name__ == "__main__":
    main()
