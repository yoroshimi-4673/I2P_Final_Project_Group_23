"""Export project text with source locations and available English translations."""
import ast
import json
import re
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "遊戲文本總整理.md"
HAN = re.compile(r"[\u3400-\u9fff]")
SKIP = {".git", ".venv", "__pycache__", ".vscode", ".codex", ".agents"}
TEXT_FIELDS = {
    "text", "name", "title", "description", "desc", "prompt", "speaker",
    "hint", "objective", "result_text", "label", "message", "summary", "content",
    "interaction_label", "action", "dialogue", "instructions",
}
ASSET = re.compile(r"^(?:assets[/\\]|https?://|[A-Za-z]:[/\\])|\.(?:png|jpg|jpeg|mp3|wav|json|py|ttf)$", re.I)


class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(data.strip())


def main():
    catalog = json.loads((ROOT / "data/locales/en.json").read_text(encoding="utf8"))
    sections = []
    seen = set()

    def add(rows, value, location, field=""):
        if not isinstance(value, str) or not value.strip() or ASSET.search(value):
            return
        if not HAN.search(value) and not (
            field in TEXT_FIELDS and re.search(r"[A-Za-z]{2}", value)
            and (" " in value or value in catalog.values())
        ):
            return
        rows[value].append(location)
        seen.add(value)

    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or any(part in SKIP for part in rel.parts):
            continue
        if rel.parts[:2] == ("managers", "data") or path == OUTPUT:
            continue
        if rel.as_posix() == "data/locales/en.json":
            continue
        suffix = path.suffix.lower()
        if suffix not in {".json", ".py", ".md", ".txt", ".csv", ".html"}:
            continue
        rows = defaultdict(list)
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (UnicodeError, OSError):
            continue
        if suffix == ".json":
            try:
                data = json.loads(source)
            except ValueError:
                continue

            def visit(value, pointer="", field=""):
                if isinstance(value, dict):
                    for key, child in value.items():
                        escaped = str(key).replace("~", "~0").replace("/", "~1")
                        visit(child, pointer + "/" + escaped, str(key))
                elif isinstance(value, list):
                    for index, child in enumerate(value):
                        visit(child, pointer + "/" + str(index), field)
                else:
                    add(rows, value, pointer or "/", field)

            visit(data)
        elif suffix == ".py":
            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue
            docstrings = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.body and isinstance(node.body[0], ast.Expr):
                        docstrings.add(id(node.body[0].value))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                    add(rows, node.value, "L" + str(node.lineno), "text")
                elif isinstance(node, ast.JoinedStr):
                    parts = [
                        part.value if isinstance(part, ast.Constant) else "{…}"
                        for part in node.values
                    ]
                    add(rows, "".join(parts), "L" + str(node.lineno), "text")
        else:
            if suffix == ".html":
                parser = HTMLText()
                parser.feed(source)
                source = "\n".join(parser.parts)
            for number, line in enumerate(source.splitlines(), 1):
                if line.strip():
                    rows[line.strip()].append("L" + str(number))
        if rows:
            sections.append((rel.as_posix(), rows))

    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", "<br>").replace("\r", "")

    lines = [
        "# 遊戲文本總整理", "",
        "依來源檔案整理。英文欄為目前翻譯表中的對應內容，空白表示沒有完整對應。", "",
        "包含資料、程式中的文字字串及專案文件。程式字串可能包含開發用文字和動態片段。"
        "已略過套件環境、版本控制資料、快取、玩家本機存檔與圖片內嵌文字。", "",
    ]
    for filename, rows in sections:
        lines.extend(["## " + filename, "", "| 來源位置 | 原文 | English |", "| --- | --- | --- |"])
        for value, locations in rows.items():
            english = catalog.get(value, "") if HAN.search(value) else value
            location = ", ".join(dict.fromkeys(locations))
            lines.append("| " + " | ".join(map(cell, (location, value, english))) + " |")
        lines.append("")
    extra = [(key, value) for key, value in catalog.items() if key not in seen]
    lines.extend(["## 翻譯表其餘條目", "", "| 原文 | English |", "| --- | --- |"])
    for key, value in extra:
        lines.append("| " + cell(key) + " | " + cell(value) + " |")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"{OUTPUT}: {len(sections)} files, {len(seen)} distinct strings")


if __name__ == "__main__":
    main()
