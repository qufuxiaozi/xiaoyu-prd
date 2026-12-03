"""Check the numbered chapter structure of a UTF-8 Markdown PRD V2.0."""

import argparse
from pathlib import Path
import re
import sys


CHAPTER = re.compile(r"^##[ \t]+([一二三四五六七八九十]+、.+?)\s*$")
QUALIFIER = re.compile(r"\s*(?:（[^（）]+）|\([^()]+\))$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def sections(markdown: str):
    result = []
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
            result.append((QUALIFIER.sub("", title), []))
        elif result:
            result[-1][1].append((line, bool(active_fence)))
    return result


AC = re.compile(r"\bAC-[0-9]+\b", re.ASCII)


def rows(lines, required):
    header = []
    for line, fenced in lines:
        if fenced or "|" not in line:
            header = []
            continue
        cells = [c.strip().strip("*`") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if required <= set(cells):
            header = cells
        elif header and len(cells) == len(header) and not all(re.fullmatch(r":?-+:?", c) for c in cells):
            yield dict(zip(header, cells))


def handoff_errors(parts):
    for title, lines in parts:
        if not any(line.strip() and (fenced or not line.lstrip().startswith("#")) for line, fenced in lines):
            yield f"{title} 缺少正文"
    standards = set()
    for row in rows(parts[9][1], {"验收标准编号"}):
        value = row["验收标准编号"]
        if AC.fullmatch(value):
            standards.add(value)
    if not standards:
        yield "第十章缺少有效验收标准表（编号示例 AC-001）"
    features = list(rows(parts[2][1], {"功能编号", "优先级", "本期范围", "验收标准编号"}))
    if not features:
        yield "第三章缺少可读取的 3.4 功能列表或必需列"
    for row in features:
        if row["本期范围"] not in {"本期", "后续"}:
            yield f"{row['功能编号']} 本期范围应填写本期或后续"
        if row["本期范围"] == "本期" and row["优先级"] == "P0" and not AC.search(row["验收标准编号"]):
            yield f"{row['功能编号']} 本期 P0 缺少验收标准编号"
    for title, lines in parts:
        refs = {ref for line, fenced in lines if not fenced for ref in AC.findall(line)}
        for missing in sorted(refs - standards):
            yield f"{title} 引用未定义的 {missing}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prd", type=Path, help="Path to the completed Markdown PRD")
    parser.add_argument("--handoff", action="store_true", help="检查研发交接所需的正文和验收引用")
    args = parser.parse_args()
    template = Path(__file__).resolve().parents[1] / "references" / "v2.md"
    try:
        expected = [title for title, _ in sections(template.read_text(encoding="utf-8-sig"))]
        parts = sections(args.prd.read_text(encoding="utf-8-sig"))
        actual = [title for title, _ in parts]
    except (OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 2

    if len(expected) != 10:
        print("技能模板应包含十章，请检查 references/v2.md。", file=sys.stderr)
        return 2
    if actual == expected:
        if args.handoff:
            errors = list(handoff_errors(parts))
            if errors:
                print("\n".join(errors), file=sys.stderr)
                return 1
            print("研发交接结构与验收编号检查通过。")
        print("PRD V2.0 十章结构检查通过。")
        return 0

    print("PRD V2.0 十章结构有差异。", file=sys.stderr)
    print("预期顺序：" + " / ".join(expected), file=sys.stderr)
    print("实际顺序：" + (" / ".join(actual) or "未找到编号章标题"), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
