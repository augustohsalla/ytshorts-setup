"""Repo checks (standard library unittest). Run: python -m unittest discover tests"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PY = sys.executable
ENGINE = REPO / "plugins/shorts-production/skills/shorts-production/engine"
FACT_RECORD = REPO / "plugins/shorts-integrity/skills/fact-checker/scripts/fact_record.py"
EXAMPLE = REPO / "examples/blocks/example-number.json"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(Path(path).parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def run(args, cwd=None):
    return subprocess.run([PY, *map(str, args)], cwd=cwd, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace")


class GateContract(unittest.TestCase):
    """The fact-check hash lives in two places; they must agree."""

    def test_claim_keys_and_hash_equal(self):
        fr = load(FACT_RECORD, "fact_record")
        with tempfile.TemporaryDirectory() as t:
            cwd = os.getcwd()
            os.chdir(t)
            try:
                bl = load(ENGINE / "block.py", "block")
            finally:
                os.chdir(cwd)
        self.assertEqual(tuple(fr.CLAIM_KEYS), tuple(bl.CLAIM_KEYS))
        spec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(fr.claims_hash(spec), bl.claims_hash(spec))
        spec["lines"][0]["text"] += " changed"
        self.assertNotEqual(fr.claims_hash(spec), bl.claims_hash(json.loads(EXAMPLE.read_text(encoding="utf-8"))))

    def test_elevenlabs_copies_identical(self):
        a = REPO / "plugins/shorts-production/skills/elevenlabs-voice/scripts/elevenlabs.py"
        self.assertEqual(a.read_bytes(), (ENGINE / "elevenlabs.py").read_bytes())


class Hygiene(unittest.TestCase):
    def test_portability_lint(self):
        r = run([REPO / "scripts/check_portability.py"], cwd=REPO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_catalog_up_to_date(self):
        r = run([REPO / "scripts/build_catalog.py", "--check"], cwd=REPO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_json_files_parse(self):
        for p in list((REPO / "plugins").rglob("*.json")) + [REPO / "integrations/integrations.json", REPO / ".claude-plugin/marketplace.json"]:
            if "node_modules" in p.parts:
                continue
            with self.subTest(p=p.name):
                json.loads(p.read_text(encoding="utf-8"))

    def test_every_plugin_registered_and_manifested(self):
        reg = json.loads((REPO / "plugins/REGISTRY.json").read_text(encoding="utf-8"))["plugins"]
        market = json.loads((REPO / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        listed = {p["name"] for p in market["plugins"]}
        for d in sorted((REPO / "plugins").iterdir()):
            if d.is_dir():
                self.assertIn(d.name, reg, d.name)
                self.assertIn(d.name, listed, d.name)
                self.assertTrue((d / ".claude-plugin/plugin.json").exists(), d.name)

    def test_knowledge_files_referenced_exist(self):
        import re
        names = {p.name for p in (REPO / "knowledge").glob("*.md")}
        for md in (REPO / "plugins").rglob("*.md"):
            for ref in re.findall(r"knowledge/([A-Za-z0-9_-]+\.md)", md.read_text(encoding="utf-8", errors="replace")):
                self.assertIn(ref, names, f"{md.name} -> knowledge/{ref}")

    def test_local_links_in_docs_resolve(self):
        import re
        for md in [REPO / "README.md", REPO / "README.pt-BR.md", *(REPO / "docs").glob("*.md"), *(REPO / "knowledge").glob("*.md")]:
            text = md.read_text(encoding="utf-8")
            for target in re.findall(r"\]\((?!https?://|#|mailto:)([^)#\s]+)", text):
                with self.subTest(doc=md.name, link=target):
                    self.assertTrue((md.parent / target).exists(), f"{md.name}: {target}")


class WorkspaceFlow(unittest.TestCase):
    def test_init_doctor_gate_render(self):
        with tempfile.TemporaryDirectory() as t:
            ws = Path(t) / "ws"
            r = run([REPO / "scripts/init_workspace.py", "--dest", ws, "--channel", "demo", "--agent", "codex"], cwd=REPO)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            for f in ("CONTEXT.md", "AGENTS.md", "channels/demo.md", ".env", "knowledge/decision-log.md", ".agents/skills/fact-checker/SKILL.md"):
                self.assertTrue((ws / f).exists(), f)
            r = run([REPO / "scripts/doctor.py", "--workspace", ws], cwd=REPO)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            # gate: no record -> refuse; record -> ok; edit -> refuse again
            blocks = ws / "runs/demo/2026-W01/blocks"
            blocks.mkdir(parents=True)
            spec = blocks / "ex.json"
            shutil.copy(EXAMPLE, spec)
            skills = ws / ".agents/skills"
            block = skills / "shorts-production/engine/block.py"
            fr = skills / "fact-checker/scripts/fact_record.py"
            r = run([block, "check", spec], cwd=ws)
            self.assertNotEqual(r.returncode, 0, "gate must refuse an unchecked block")
            r = run([fr, "record", spec, "--verdict", "VERIFIED", "--source", "https://example.org/a",
                     "--source", "https://example.org/b", "--by", "test", "--summary", "unit test", "--in-force"], cwd=ws)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = run([block, "check", spec], cwd=ws)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            data = json.loads(spec.read_text(encoding="utf-8"))
            data["lines"][0]["text"] = "A different claim entirely"
            spec.write_text(json.dumps(data), encoding="utf-8")
            r = run([block, "check", spec], cwd=ws)
            self.assertNotEqual(r.returncode, 0, "gate must refuse a claim edited after verification")


if __name__ == "__main__":
    unittest.main()
