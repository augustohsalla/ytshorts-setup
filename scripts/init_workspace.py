#!/usr/bin/env python3
"""Create a workspace (the folder where channels, runs and brand assets live) from templates/workspace.

  python scripts/init_workspace.py --dest ~/my-channels --channel my-channel
  python scripts/init_workspace.py --dest ~/my-channels --channel my-channel --agent claude     # also installs the skills

Never overwrites an existing file (use --force to). Prints the next steps.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = REPO / "templates" / "workspace"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--channel", help="slug of the first channel; creates channels/<slug>.md from the template")
    ap.add_argument("--agent", choices=["claude", "codex", "gemini", "cursor", "generic"], help="also install the skills for this agent")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    dest = Path(a.dest).expanduser().resolve()
    made = skipped = 0
    for src in sorted(TEMPLATE.rglob("*")):
        rel = src.relative_to(TEMPLATE)
        out = dest / rel
        if src.is_dir():
            out.mkdir(parents=True, exist_ok=True)
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and not a.force:
            skipped += 1
            continue
        shutil.copyfile(src, out)
        made += 1
    env = dest / ".env"
    if not env.exists():
        shutil.copyfile(dest / ".env.example", env)
    if a.channel:
        prof = dest / "channels" / f"{a.channel}.md"
        if not prof.exists():
            shutil.copyfile(dest / "channels" / "_template.md", prof)
            print(f"created channels/{a.channel}.md")
    print(f"workspace {dest}: {made} files created, {skipped} kept")
    if a.agent:
        subprocess.run([sys.executable, str(REPO / "scripts" / "install.py"), "--agent", a.agent, "--dest", str(dest)], check=True)
    print("""
Next steps
 1. Edit CONTEXT.md (settings block first) and .env (YT_API_KEY). Never commit .env.
 2. Fill channels/<slug>.md  (ask your agent: "run channel-profile for a new channel").
 3. python scripts/doctor.py --workspace <dest>      # checks tools, keys and files
 4. Read docs/getting-started.md and docs/usage.md for the first week.""")


if __name__ == "__main__":
    main()
