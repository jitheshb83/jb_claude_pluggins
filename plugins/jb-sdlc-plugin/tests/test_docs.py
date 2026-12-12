"""Docs checks: README structure, the docs/ split, links, refusal strings, glossary, example and dedupe.
Standard library only; nothing here runs the kit."""
import json
import re
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
ROOT = PLUGIN.parents[1]
DOCS = PLUGIN / "docs"
DOC_FILES = ("council.md", "conformance-and-pr.md", "cost-and-models.md", "vault-and-ledger.md",
             "components.md", "security.md")
README_HEADINGS = ["Quick start", "A worked example", "How a task flows", "What you decide at each step",
                   "What it will never do", "When something is refused", "Glossary", "Update and uninstall",
                   "Reference"]
MAPPING = {  # old README heading: (file, new heading)
    "Quick start": ("README.md", "Quick start"),
    "How a task flows": ("README.md", "How a task flows"),
    "What's protected": ("docs/security.md", "What's protected"),
    "Everyday commands": ("docs/components.md", "Everyday commands"),
    "Council and judge": ("docs/council.md", "Council and judge"),
    "Conformance and the PR body": ("docs/conformance-and-pr.md", "Conformance and the PR body"),
    "Cost and models": ("docs/cost-and-models.md", "Cost and models"),
    "Vault, ledger and budgets": ("docs/vault-and-ledger.md", "Vault, ledger and budgets"),
    "Components": ("docs/components.md", "Components"),
    "Files it writes": ("docs/components.md", "Files it writes"),
    "Switches and failure behaviour": ("docs/security.md", "Switches and failure behaviour"),
    "Tests": ("docs/components.md", "Tests and evals"),
    "Roadmap": ("docs/components.md", "Release history"),
    "Details": ("docs/security.md", "Details"),
}
TERMS = ("gate", "track", "spec", "plan", "lane", "council", "seat", "lens", "judge", "round", "ESCALATED",
         "OVERRIDDEN", "conformance", "vault", "ledger", "feature directory")
RECIPE = '> "$(dirname "$P")/review-tests.txt"'
BASELINE_WORDS = 4123


def read(rel):
    p = PLUGIN / rel
    assert p.is_file(), f"missing {rel}"
    return p.read_text()


def norm(text):
    return " ".join(text.split())


def sections(text):
    """{'## heading': body} for level-2 headings outside fenced blocks, plus '' for the part before the first."""
    out, cur, fenced = {"": []}, "", False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
            continue
        out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def section(text, name):
    secs = sections(text)
    assert name in secs, f"missing section {name}"
    return secs[name]


def headings(text):
    return [k for k in sections(text) if k]


def strip_fences(text):
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def slug(heading):
    h = re.sub(r"[^\w\s-]", "", heading.lower().replace("`", ""))
    return re.sub(r"\s", "-", h.strip())


def anchors(text):
    seen, out = {}, set()
    for h in re.findall(r"^#{1,6}\s+(.+?)\s*$", strip_fences(text), flags=re.M):
        s = slug(h)
        n = seen.get(s, 0)
        out.add(s if n == 0 else f"{s}-{n}")
        seen[s] = n + 1
    return out


def words(text):
    return len(text.split())


class DocsTest(unittest.TestCase):
    def test_docs_structure(self):
        text = read("README.md")
        self.assertEqual(headings(text), README_HEADINGS)
        self.assertLessEqual(words(text), 2200)
        self.assertGreaterEqual(words(sections(text)[""].split("\n", 1)[1]), 30, "introduction before the first ##")

    def test_docs_mapping(self):
        for name in DOC_FILES:
            self.assertTrue((DOCS / name).is_file(), f"docs/{name}")
        for old, (rel, new) in MAPPING.items():
            secs = sections(read(rel))
            self.assertIn(new, secs, f"{old} -> {rel}")
            self.assertGreaterEqual(words(secs[new]), 40, f"{rel} {new}")

    def test_docs_coverage(self):
        src = read("scripts/sdlc.py")
        comp = read("docs/components.md")
        spans = set(re.findall(r"`([^`\n]+)`", strip_fences(comp)))
        cmds = section(comp, "Everyday commands")
        top = re.findall(r'sub\.add_parser\("([a-z-]+)"', src)
        self.assertGreaterEqual(len(top), 14)
        for name in top:
            self.assertRegex(cmds, rf"`{re.escape(name)}[ `\\|]", f"subcommand {name}")
        nested = {"vault": ("note", "log", "show", "cost"), "council": ("record", "diff", "override")}
        for parent, names in nested.items():
            row = next(r for r in cmds.splitlines() if re.match(rf"\| `{parent}\b", r))
            for n in names:
                self.assertRegex(row, rf"\b{n}\b", f"{parent} {n}")

        def named(*candidates):
            return any(c in spans for c in candidates)

        for p in sorted((PLUGIN / "hooks").iterdir()):
            if p.suffix == ".py" or p.name == "hooks.json":
                self.assertTrue(named(p.name, f"hooks/{p.name}"), f"hooks/{p.name}")
        for p in sorted((PLUGIN / "references").glob("*.md")):
            self.assertTrue(named(p.name, f"references/{p.name}"), p.name)
        for p in sorted((PLUGIN / "agents").glob("*.md")):
            self.assertTrue(named(p.stem, f"agents/{p.name}"), p.stem)
        for p in sorted((PLUGIN / "skills").iterdir()):
            if p.is_dir():
                self.assertTrue(named(p.name, f"skills/{p.name}", f"skills/{p.name}/"), p.name)
        for p in sorted((PLUGIN / "evals").iterdir()):
            if p.is_dir():
                self.assertTrue(named(p.name, f"evals/{p.name}", f"evals/{p.name}/"), p.name)
        for hook in ("githooks/", "pre-push", "pre-commit", "pre-merge-commit", "reference-transaction"):
            self.assertIn(hook, spans)

    def test_docs_links(self):
        files = [PLUGIN / "README.md", *sorted(DOCS.glob("*.md")), PLUGIN / "references" / "council.md"]
        checked = 0
        for f in files:
            text = strip_fences(f.read_text())
            text = re.sub(r"`[^`\n]*`", "", text)
            for target in re.findall(r"\]\(([^)\s]+)\)", text):
                if re.match(r"[a-z]+:", target):
                    continue
                path, _, frag = target.partition("#")
                dest = (f.parent / path).resolve() if path else f
                self.assertTrue(dest.exists(), f"{f.name}: {target}")
                if frag:
                    self.assertIn(frag, anchors(dest.read_text()), f"{f.name}: {target}")
                checked += 1
        self.assertGreaterEqual(checked, 20)

    def test_docs_refusals(self):
        readme = read("README.md")
        sec = section(readme, "When something is refused")
        rows = [[c.strip() for c in r.strip().strip("|").split("|")]
                for r in sec.splitlines() if r.startswith("|") and not re.match(r"\|[\s|:-]+$", r)][1:]
        self.assertGreaterEqual(len(rows), 7)
        source = "\n".join([read("scripts/sdlc.py"), read("githooks/githook.py"),
                            *(p.read_text() for p in (PLUGIN / "hooks").glob("*.py"))])
        for row in rows:
            self.assertEqual(len(row), 3)
            self.assertTrue(all(row), row)
            frags = re.findall(r"`([^`]+)`", row[0])
            self.assertTrue(frags, row)
            for frag in frags:
                self.assertNotIn("{", frag)
                self.assertIn(frag, source)
        self.assertIn("refused — only a plain", readme)
        self.assertNotIn("and you approve it.", norm(section(readme, "A worked example")))
        self.assertNotIn("you run `approve`", read("docs/components.md"))
        for switch in ("SDLC_GATES", "SDLC_ALLOW_PUSH"):
            self.assertNotIn(switch, readme)

    def test_docs_never_do(self):
        sec = section(read("README.md"), "What it will never do")
        self.assertEqual(len([ln for ln in sec.splitlines() if ln.startswith("- ")]), 5)
        flat = norm(sec)
        self.assertIn("determined adversary", flat)
        self.assertIn("inside Claude Code sessions", flat)
        self.assertRegex(sec, r"\]\(docs/security\.md[^)]*\)")
        sec_doc = norm(read("docs/security.md"))
        self.assertIn("refuses git and gh commands", sec_doc)
        self.assertIn("stay refused", sec_doc)

    def test_docs_glossary(self):
        text = read("README.md")
        gloss = section(text, "Glossary")
        for term in TERMS:
            self.assertIn(f"**{term}**", gloss, term)
        self.assertIn("](#glossary)", sections(text)[""])

    def test_docs_example(self):
        example = section(read("README.md"), "A worked example")
        names = set(re.findall(r"`([\w-]+\.(?:md|json))`", example))
        self.assertGreaterEqual(len(names), 5, names)
        written = set(re.findall(r"[\w-]+\.(?:md|json)", section(read("docs/components.md"), "Files it writes")))
        self.assertLessEqual(names, written)

    def test_docs_private_data(self):
        for name in DOC_FILES:
            self.assertTrue((DOCS / name).is_file(), f"docs/{name}")
        for f in [PLUGIN / "README.md", *DOCS.glob("*.md")]:
            text = f.read_text()
            self.assertNotRegex(text, r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", f.name)
            self.assertNotIn("sk-ant-", text)
        example = section(read("README.md"), "A worked example")
        self.assertNotRegex(example, r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
        self.assertNotRegex(example, r"[$€£]\s?\d|\b\d[\d.,]*\s?(?:USD|EUR|NOK|kr)\b")

    def test_docs_prices(self):
        text = read("docs/cost-and-models.md")
        self.assertIn("100K", text)
        self.assertRegex(text, r"claude-api reference, cached \d{4}-\d{2}-\d{2}")

    def test_docs_dedupe(self):
        files = [PLUGIN / "README.md", *sorted(DOCS.glob("*.md")), *sorted((PLUGIN / "references").glob("*.md")),
                 *sorted((PLUGIN / "skills").glob("*/SKILL.md")), *sorted((PLUGIN / "agents").glob("*.md"))]
        texts = {f: f.read_text() for f in files}
        self.assertEqual(sum(t.count(RECIPE) for t in texts.values()), 1)
        self.assertEqual(sum(len(re.findall(r"re-records? round 3", norm(t), flags=re.I)) for t in texts.values()), 1)
        self.assertRegex(read("docs/council.md"), r"\]\([^)]*references/council\.md[^)]*\)")
        self.assertRegex(read("references/council.md"), r"\]\([^)]*sdlc-review/SKILL\.md[^)]*\)")
        self.assertEqual(norm(read("skills/sdlc-review/SKILL.md")).lower().count("no gaps"), 1)
        agent_facing = ("references/council.md", "skills/sdlc-review/SKILL.md", "skills/sdlc/SKILL.md")
        self.assertLess(sum(words(read(p)) for p in agent_facing), BASELINE_WORDS)

    def test_main_skill_size(self):
        self.assertLessEqual(len(read("skills/sdlc/SKILL.md").encode()), 9500)
        self.assertTrue((PLUGIN / "references" / "parallel.md").is_file())
        self.assertIn("references/parallel.md", read("skills/sdlc/SKILL.md"))

    def test_docs_manifest(self):
        plugin = json.loads(read(".claude-plugin/plugin.json"))["description"]
        descriptions = [plugin]
        market = ROOT / ".claude-plugin" / "marketplace.json"
        if market.is_file():
            entry = next(p for p in json.loads(market.read_text())["plugins"] if p["name"] == "jb-sdlc-plugin")
            descriptions.append(entry["description"])
        else:
            print("marketplace.json not found: running outside the repo, skipped")
        for d in descriptions:
            for word in ("council", "conformance", "PR"):
                self.assertIn(word, d)


if __name__ == "__main__":
    unittest.main()
