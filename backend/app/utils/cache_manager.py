import json
import shutil
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent.parent.parent / ".cache"


class CacheManager:
    def __init__(self, cache_dir: Path = CACHE_DIR):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _filepath(self, key: str) -> Path:
        safe_key = key.replace("/", "_").replace("\\", "_").replace(" ", "_")
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> dict | None:
        path = self._filepath(key)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def set(self, key: str, value: dict) -> None:
        path = self._filepath(key)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)

    def exists(self, key: str) -> bool:
        return self._filepath(key).exists()

    def get_or_set(self, key: str, compute_fn) -> dict:
        cached = self.get(key)
        if cached is not None:
            return cached
        result = compute_fn()
        self.set(key, result)
        return result

    def clear_all(self) -> None:
        if self.cache_dir.exists():
            for f in self.cache_dir.iterdir():
                if f.is_file():
                    f.unlink()


cache_manager = CacheManager()
