"""獨立於遊戲存檔槽的永久結局圖鑑。"""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from story.chapter3_story import BAD_END
from story.chapter4_story import COMPLETE, B_COMPLETE
from story.final_story import ENDINGS_BY_SCENE
from story.water_ending import END as WATER_END


COMPLETED_ENDINGS = {
    COMPLETE: "tomorrow", B_COMPLETE: "first_day", **ENDINGS_BY_SCENE,
    WATER_END: "water_world", BAD_END: "bad_end_01",
}

ROOT = Path(__file__).resolve().parents[1]
ENDINGS = json.loads((ROOT / "data" / "endings.json").read_text(encoding="utf-8"))
# An empty optional path uses the same scene preview as an omitted path.
for entry in ENDINGS.values():
    if entry.get("art") == "":
        del entry["art"]


class EndingManager:
    def __init__(self, path=None):
        data_dir = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
        self.path = Path(path) if path is not None else data_dir / "CountTo100" / "endings.json"

    def entries(self):
        return [
            {
                "id": ending_id,
                "tag": info.get("tag", ""),
                "title": info.get("title", ""),
                "description": info.get("description", ""),
                "art": info.get("art"),
            }
            for ending_id, info in ENDINGS.items()
        ]

    def unlocked(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError):
            return set()
        values = data.get("unlocked") if isinstance(data, dict) else None
        if not isinstance(values, list):
            return set()
        return {
            value for value in values
            if isinstance(value, str) and value in ENDINGS
        }

    def is_unlocked(self, ending_id):
        return ending_id in self.unlocked()

    def unlock(self, ending_id):
        if ending_id not in ENDINGS:
            return False
        values = self.unlocked()
        if ending_id in values:
            return False
        values.add(ending_id)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # 同目錄先寫暫存檔再原子替換
        temporary = None
        try:
            with NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8", delete=False) as file:
                temporary = Path(file.name)
                json.dump({"unlocked": sorted(values)}, file, ensure_ascii=False)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        return True
