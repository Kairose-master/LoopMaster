"""Generate the copy-paste policies from paired English/Korean lines."""

import argparse
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "integrations/prompts"
SKILL = ROOT / "skills/loopmaster"
BEGIN = "<!-- BEGIN LOOPMASTER POLICY -->"
END = "<!-- END LOOPMASTER POLICY -->"


def replace_block(path: Path, content: str) -> str:
    text = path.read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise ValueError(f"{path}: expected one pair of policy markers")
    before, rest = text.split(BEGIN)
    _, after = rest.split(END)
    return f"{before}{BEGIN}\n\n{content}\n\n{END}{after}"


def policy_outputs() -> dict[Path, str]:
    pairs = json.loads((PROMPTS / "policy.json").read_text(encoding="utf-8"))
    if not pairs or any(
        not isinstance(pair, list) or len(pair) != 2
        or any(not isinstance(line, str) or "\n" in line for line in pair)
        or bool(pair[0]) != bool(pair[1])
        for pair in pairs
    ):
        raise ValueError("policy.json: each line must be a matched [English, Korean] pair")
    en, ko = ("\n".join(lines) for lines in zip(*pairs))
    recipe = f"### English\n\n```text\n{en}\n```\n\n### 한국어\n\n```text\n{ko}\n```"
    return {
        PROMPTS / "system-prompt.en.md": en + "\n",
        PROMPTS / "system-prompt.ko.md": ko + "\n",
        ROOT / "BotMaking.md": replace_block(ROOT / "BotMaking.md", recipe),
        SKILL / "SKILL.md": replace_block(SKILL / "SKILL.md", en),
        SKILL / "references/policy.ko.md": ko + "\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift without writing")
    args = parser.parse_args()
    changed = False
    for path, expected in policy_outputs().items():
        name = str(path.relative_to(ROOT))
        actual = path.read_text(encoding="utf-8") if path.exists() else ""
        if actual == expected:
            continue
        changed = True
        if args.check:
            print("".join(difflib.unified_diff(
                actual.splitlines(keepends=True), expected.splitlines(keepends=True),
                fromfile=name, tofile=f"{name} (expected)",
            )), end="")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")
            print(f"Updated {name}")
    return int(args.check and changed)


if __name__ == "__main__":
    raise SystemExit(main())
