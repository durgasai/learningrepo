import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

ARCHIVE_DIR = Path(os.getenv("NEWS_AGENT_ARCHIVE_DIR", "saved_briefings"))
INDEX_FILE = ARCHIVE_DIR / "index.json"


def _ensure_archive_dir(archive_dir: Path = ARCHIVE_DIR) -> Path:
    archive_dir.mkdir(parents=True, exist_ok=True)
    return archive_dir


def _load_index(index_file: Path = INDEX_FILE) -> dict:
    if not index_file.exists():
        return {"briefings": []}
    try:
        data = json.loads(index_file.read_text(encoding="utf-8"))
    except Exception:
        return {"briefings": []}
    if not isinstance(data, dict) or not isinstance(data.get("briefings"), list):
        return {"briefings": []}
    return data


def _write_index(data: dict, index_file: Path = INDEX_FILE) -> None:
    index_file.parent.mkdir(parents=True, exist_ok=True)
    index_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _safe_briefing_id() -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{ts}-{secrets.token_hex(4)}"


def _safe_username(username: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_-]", "_", (username or "").strip())
    return value[:32].lower() or "local"


def save_briefing(
    notes_text: str,
    topic: str,
    country: str = "Global",
    category: str = "Top Stories",
    archive_dir: str | Path = ARCHIVE_DIR,
    username: str = "",
) -> dict:
    archive_path = _ensure_archive_dir(Path(archive_dir))
    index_file = archive_path / "index.json"
    data = _load_index(index_file)

    briefing_id = _safe_briefing_id()
    filename = f"{briefing_id}.md"
    owner = (username or "").strip()
    if owner:
        file_path = _ensure_archive_dir(
            archive_path / "users" / _safe_username(owner)
        ) / filename
    else:
        file_path = archive_path / filename
    file_path.write_text(notes_text or "", encoding="utf-8")

    entry = {
        "id": briefing_id,
        "topic": (topic or "").strip(),
        "country": (country or "").strip() or "Global",
        "category": (category or "").strip() or "Top Stories",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "filename": filename,
    }
    if owner:
        entry["username"] = owner
    data["briefings"].insert(0, entry)
    _write_index(data, index_file)
    return entry


def list_briefings(
    archive_dir: str | Path = ARCHIVE_DIR,
    limit: int | None = None,
    username: str = "",
) -> list[dict]:
    archive_path = Path(archive_dir)
    data = _load_index(archive_path / "index.json")
    briefings = [b for b in data.get("briefings", []) if isinstance(b, dict) and b.get("id")]
    if username:
        owner = username.strip().lower()
        briefings = [
            b for b in briefings
            if str(b.get("username", "")).strip().lower() == owner
        ]
    if limit is not None:
        return briefings[: max(0, limit)]
    return briefings


_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def get_briefing(
    briefing_id: str,
    archive_dir: str | Path = ARCHIVE_DIR,
    username: str = "",
):
    if not briefing_id or not _ID_RE.fullmatch(briefing_id):
        return None, None
    archive_path = Path(archive_dir)
    data = _load_index(archive_path / "index.json")
    entry = next((b for b in data.get("briefings", []) if b.get("id") == briefing_id), None)
    if not entry:
        return None, None
    if username:
        owner = str(entry.get("username", "")).strip()
        if not owner or owner.lower() != username.strip().lower():
            return None, None
    filename = entry.get("filename") or f"{briefing_id}.md"
    if "/" in filename or "\\" in filename or not _ID_RE.fullmatch(Path(filename).stem):
        return None, None
    owner = str(entry.get("username", "")).strip()
    if owner:
        file_path = archive_path / "users" / _safe_username(owner) / filename
    else:
        file_path = archive_path / filename
    if not file_path.exists():
        return entry, ""
    try:
        text = file_path.read_text(encoding="utf-8")
    except Exception:
        text = ""
    return entry, text
