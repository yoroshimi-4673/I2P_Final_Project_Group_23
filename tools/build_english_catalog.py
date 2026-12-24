"""Build a draft English catalog with a local CTranslate2 Marian model.

Run with --model and a Python environment containing ctranslate2,
sentencepiece and opencc-python-reimplemented. Review the generated text
before release. No game text is sent to a service.
"""
import argparse
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAN = re.compile(r"[\u3400-\u9fff]")


def collect():
    strings = set()

    def add(value):
        if not isinstance(value, str) or not HAN.search(value):
            return
        if value.startswith(("assets/", "assets\\", "http", "C:/")) or ".png" in value or ".jpg" in value:
            return
        for line in value.splitlines():
            if HAN.search(line):
                strings.add(line)

    def visit(value):
        if isinstance(value, dict):
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
        else:
            add(value)

    for path in (ROOT / "data").glob("*.json"):
        visit(json.loads(path.read_text(encoding="utf-8")))
    for folder in ("ui", "story", "mechanisms", "managers", "controllers"):
        for path in (ROOT / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant):
                    add(node.value)
    for node in ast.walk(ast.parse((ROOT / "game_home.py").read_text(encoding="utf-8"))):
        if isinstance(node, ast.Constant):
            add(node.value)
    return sorted(strings)


def main():
    import ctranslate2
    import sentencepiece
    import opencc

    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    source = sentencepiece.SentencePieceProcessor(model_file=str(args.model / "source.spm"))
    target = sentencepiece.SentencePieceProcessor(model_file=str(args.model / "target.spm"))
    translator = ctranslate2.Translator(str(args.model), device="cpu", compute_type="int8")
    converter = opencc.OpenCC("t2s")
    strings = collect()
    path = ROOT / "data" / "locales" / "en.json"
    catalog = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    missing = [text for text in strings if text not in catalog]
    for start in range(0, len(missing), 32):
        batch = missing[start:start + 32]
        tokens = [source.encode(converter.convert(text), out_type=str) + ["</s>"] for text in batch]
        results = translator.translate_batch(tokens, beam_size=4, max_decoding_length=512)
        for text, result in zip(batch, results):
            catalog[text] = target.decode(result.hypotheses[0])
        if start % 320 == 0:
            print(f"{start}/{len(missing)}", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(catalog)} entries to {path}")


if __name__ == "__main__":
    main()
