"""Check the numbered chapter structure of a UTF-8 Markdown PRD V2.0."""

import argparse
from pathlib import Path
import re
import sys


CHAPTER = re.compile(r"^##[ \t]+([一二三四五六七八九十]+、.+?)\s*$")
QUALIFIER = re.compile(r"\s*(?:（[^（）]+）|\([^()]+\))$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def chapters(markdown: str) -> list[str]:
    headings = []
    active_fence = ""
    for line in markdown.splitlines():
        fence = FENCE.match(line)
        if fence:
            marker, suffix = fence.groups()
            if not active_fence:
                active_fence = marker
            elif marker.startswith(active_fence) and not suffix.strip():
                active_fence = ""
            continue
        if not active_fence and (heading := CHAPTER.match(line)):
            title = heading.group(1).strip()
            headings.append(QUALIFIER.sub("", title))
    return headings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prd", type=Path, help="Path to the completed Markdown PRD")
    args = parser.parse_args()
    template = Path(__file__).resolve().parents[1] / "references" / "v2.md"
    try:
        expected = chapters(template.read_text(encoding="utf-8-sig"))
        actual = chapters(args.prd.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 2

    if len(expected) != 10:
        print("技能模板应包含十章，请检查 references/v2.md。", file=sys.stderr)
        return 2
    if actual == expected:
        print("PRD V2.0 十章结构检查通过。")
        return 0

    print("PRD V2.0 十章结构有差异。", file=sys.stderr)
    print("预期顺序：" + " / ".join(expected), file=sys.stderr)
    print("实际顺序：" + (" / ".join(actual) or "未找到编号章标题"), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
