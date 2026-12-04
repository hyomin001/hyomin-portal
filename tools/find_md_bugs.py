"""HTML 마크다운 렌더링 위험 지점 탐지기 (정교화판).

st.markdown()/st.write() 에 넘기는 문자열 리터럴을 AST로 뜯어,
마크다운이 '들여쓴 코드 블록'으로 바꿔버리는 지점만 정확히 찾는다.

마크다운 규칙
  * 텍스트는 빈 줄로 '블록'이 나뉜다.
  * 어떤 블록의 첫 줄이 4칸 이상 들여써 있고 '<tag'로 시작하면
    그 블록 전체가 코드 블록(<pre>)이 되어 HTML이 글자로 보인다.
  * 한 번 HTML 블록이 시작되면, 빈 줄이 나오기 전까지의 줄은
    들여쓰기와 무관하게 그대로 HTML로 들어간다.
"""
import ast
import sys
from pathlib import Path

BLOCK_TAGS = ("div", "span", "table", "p", "h1", "h2", "h3", "h4", "h5", "h6",
              "img", "style", "section", "ul", "ol", "li", "a", "iframe",
              "header", "footer", "nav", "center", "font", "button", "form",
              "tr", "td", "th", "tbody", "thead")


def literal_text(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        out = []
        for v in node.values:
            out.append(v.value if isinstance(v, ast.Constant) else "X")
        return "".join(out)
    return None


def segments(text):
    """빈 줄 기준으로 (시작줄번호, [줄...]) 목록을 만든다."""
    segs, cur, start = [], [], 0
    for i, ln in enumerate(text.split("\n")):
        if ln.strip() == "":
            if cur:
                segs.append((start, cur))
            cur = []
        else:
            if not cur:
                start = i
            cur.append(ln)
    if cur:
        segs.append((start, cur))
    return segs


def looks_like_html(line: str) -> bool:
    s = line.strip().lower()
    if not s.startswith("<"):
        return False
    return any(s.startswith("<" + t) for t in BLOCK_TAGS)


def scan(path):
    src = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [(0, "SYNTAX", str(e))]
    issues = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if not (isinstance(fn, ast.Attribute) and fn.attr in ("markdown", "write")):
            continue
        if not node.args:
            continue
        text = literal_text(node.args[0])
        if text is None or "<" not in text:
            continue
        for start, seg in segments(text):
            first = seg[0]
            ind = len(first) - len(first.lstrip(" "))
            if ind >= 4 and looks_like_html(first):
                issues.append((node.lineno, "CODEBLOCK",
                               f"seg@{start}: {first.strip()[:80]}"))
    return issues


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    files = sorted(p for p in root.rglob("*.py")
                   if not any(x in p.parts for x in (".git", "tools", "tests")))
    total = 0
    hit_files = 0
    for p in files:
        found = scan(p)
        if found:
            hit_files += 1
        for line, rule, detail in found:
            total += 1
            print(f"{p}:{line}\t{rule}\t{detail}")
    print(f"\nTOTAL {total} in {hit_files} files")


if __name__ == "__main__":
    main()
