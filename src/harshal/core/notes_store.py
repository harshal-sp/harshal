import os
import re
import hashlib
import datetime
from pathlib import Path
from typing import Optional

try:
    import yaml
except ImportError:
    # Minimal YAML parser fallback for frontmatter
    class yaml:
        @staticmethod
        def safe_load(s):
            if not s or not s.strip():
                return {}
            result = {}
            current_key = None
            current_list = None
            for line in s.strip().split("\n"):
                line = line.rstrip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("  - "):
                    if current_list is not None:
                        current_list.append(line[4:].strip().strip('"').strip("'"))
                    continue
                if ":" in line:
                    k, v = line.split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    if v == "" or v is None:
                        result[k] = []
                        current_key = k
                        current_list = result[k]
                    elif v.startswith("[") and v.endswith("]"):
                        # Inline list
                        items = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
                        result[k] = items
                        current_key = None
                        current_list = None
                    elif v.startswith('"') and v.endswith('"'):
                        result[k] = v[1:-1]
                        current_key = None
                        current_list = None
                    elif v.startswith("'") and v.endswith("'"):
                        result[k] = v[1:-1]
                        current_key = None
                        current_list = None
                    else:
                        result[k] = v
                        current_key = None
                        current_list = None
            return result

        @staticmethod
        def dump(data, **kwargs):
            lines = []
            for k, v in data.items():
                if isinstance(v, list):
                    lines.append(f"{k}:")
                    for item in v:
                        lines.append(f"  - {item}")
                elif isinstance(v, bool):
                    lines.append(f"{k}: {'true' if v else 'false'}")
                else:
                    lines.append(f"{k}: {v}")
            return "\n".join(lines)

NOTES_DIR_NAME = "harshal-notes"

def get_notes_dir() -> Path:
    """Get or create the notes directory. Checks config first, defaults to ~/harshal-notes/."""
    try:
        from harshal.core.config import ConfigManager
        config = ConfigManager()
        custom_dir = config.get("notes.directory")
        if custom_dir:
            notes_dir = Path(custom_dir).expanduser()
            notes_dir.mkdir(parents=True, exist_ok=True)
            return notes_dir
    except Exception:
        pass

    notes_dir = Path.home() / NOTES_DIR_NAME
    notes_dir.mkdir(parents=True, exist_ok=True)
    return notes_dir


def _parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter from markdown content. Returns (metadata, body)."""
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
                body = parts[2].strip()
                return meta, body
            except Exception:
                pass
    return {}, content


def _build_frontmatter(metadata: dict, body: str) -> str:
    """Build markdown content with YAML frontmatter."""
    fm_lines = ["---"]
    for key, value in metadata.items():
        if isinstance(value, list):
            fm_lines.append(f"{key}:")
            for item in value:
                fm_lines.append(f"  - {item}")
        else:
            fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    fm_lines.append("")
    return "\n".join(fm_lines) + "\n" + body


def _sanitize_filename(text: str, max_len: int = 50) -> str:
    """Create a filesystem-safe filename from text."""
    safe = re.sub(r'[^\w\s-]', '', text.lower())
    safe = re.sub(r'[\s]+', '-', safe).strip('-')
    return safe[:max_len] if safe else "untitled"


def _generate_filename(content: str, tags: list = None) -> str:
    """Generate a unique filename for a note."""
    now = datetime.datetime.now()
    date_prefix = now.strftime("%Y-%m-%d")
    hash_suffix = hashlib.md5(content.encode()).hexdigest()[:6]

    first_line = content.strip().split("\n")[0][:60]
    slug = _sanitize_filename(first_line)

    filename = f"{date_prefix}-{slug}-{hash_suffix}.md"
    return filename


def add_note(content: str, tags: list = None) -> Path:
    """Save a note as a .md file with YAML frontmatter."""
    notes_dir = get_notes_dir()
    now = datetime.datetime.now()

    metadata = {
        "date": now.strftime("%Y-%m-%d %H:%M:%S"),
        "tags": tags or [],
    }

    filename = _generate_filename(content, tags)
    filepath = notes_dir / filename

    file_content = _build_frontmatter(metadata, content)
    filepath.write_text(file_content, encoding="utf-8")
    return filepath


def _ensure_date_str(val) -> str:
    """Ensure date value is a string."""
    if isinstance(val, str):
        return val
    if hasattr(val, 'strftime'):
        return val.strftime("%Y-%m-%d %H:%M:%S")
    return str(val) if val else ""


def list_notes(tag: str = None, limit: int = 30) -> list[dict]:
    """List notes with optional tag filtering, sorted newest first."""
    notes_dir = get_notes_dir()
    results = []

    md_files = sorted(notes_dir.glob("*.md"), reverse=True)

    for filepath in md_files:
        if len(results) >= limit:
            break

        try:
            raw = filepath.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)

            note_tags = meta.get("tags", [])
            if isinstance(note_tags, str):
                note_tags = [t.strip() for t in note_tags.split(",") if t.strip()]

            if tag:
                if tag.lower() not in [t.lower() for t in note_tags]:
                    continue

            date_val = _ensure_date_str(meta.get("date", filepath.stem[:10]))

            results.append({
                "id": filepath.stem,
                "filename": filepath.name,
                "filepath": str(filepath),
                "content": body,
                "tags": note_tags,
                "date": date_val,
                "preview": body[:80].replace("\n", " "),
            })
        except Exception:
            continue

    return results


def search_notes(query: str) -> list[dict]:
    """Search notes for a query string across content and tags."""
    notes_dir = get_notes_dir()
    results = []
    query_lower = query.lower()

    for filepath in sorted(notes_dir.glob("*.md"), reverse=True):
        try:
            raw = filepath.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)

            note_tags = meta.get("tags", [])
            if isinstance(note_tags, str):
                note_tags = [t.strip() for t in note_tags.split(",") if t.strip()]

            searchable = (body + " " + " ".join(note_tags)).lower()
            if query_lower in searchable:
                date_val = _ensure_date_str(meta.get("date", filepath.stem[:10]))
                results.append({
                    "id": filepath.stem,
                    "filename": filepath.name,
                    "filepath": str(filepath),
                    "content": body,
                    "tags": note_tags,
                    "date": date_val,
                    "preview": body[:80].replace("\n", " "),
                })
        except Exception:
            continue

    return results


def read_note(filename: str) -> Optional[dict]:
    """Read a single note by filename."""
    notes_dir = get_notes_dir()
    filepath = notes_dir / filename

    if not filepath.exists():
        # Try matching by stem
        matches = list(notes_dir.glob(f"{filename}*.md"))
        if matches:
            filepath = matches[0]
        else:
            return None

    try:
        raw = filepath.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(raw)

        note_tags = meta.get("tags", [])
        if isinstance(note_tags, str):
            note_tags = [t.strip() for t in note_tags.split(",") if t.strip()]

        return {
            "id": filepath.stem,
            "filename": filepath.name,
            "filepath": str(filepath),
            "content": body,
            "tags": note_tags,
            "date": _ensure_date_str(meta.get("date", filepath.stem[:10])),
        }
    except Exception:
        return None


def delete_note(filename: str) -> bool:
    """Delete a note file."""
    notes_dir = get_notes_dir()
    filepath = notes_dir / filename

    if not filepath.exists():
        matches = list(notes_dir.glob(f"{filename}*.md"))
        if matches:
            filepath = matches[0]
        else:
            return False

    if filepath.suffix == ".md":
        filepath.unlink()
        return True
    return False


def update_note(filename: str, content: str, tags: list = None) -> Optional[Path]:
    """Update an existing note's content and/or tags."""
    notes_dir = get_notes_dir()
    filepath = notes_dir / filename

    if not filepath.exists():
        matches = list(notes_dir.glob(f"{filename}*.md"))
        if matches:
            filepath = matches[0]
        else:
            return None

    existing_meta, _ = _parse_frontmatter(filepath.read_text(encoding="utf-8"))

    metadata = {
        "date": existing_meta.get("date", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "tags": tags if tags is not None else existing_meta.get("tags", []),
        "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    file_content = _build_frontmatter(metadata, content)
    filepath.write_text(file_content, encoding="utf-8")
    return filepath


def migrate_from_db() -> int:
    """One-time migration: export SQLite notes to .md files. Returns count migrated."""
    try:
        from harshal.core.database import query_db
        rows = query_db(
            "SELECT id, content, tags, created_at FROM notes ORDER BY created_at ASC"
        )
    except Exception:
        return 0

    if not rows:
        return 0

    count = 0
    for row in rows:
        try:
            existing = list_notes()
            filenames = [n["id"] for n in existing]
            if any(str(row["id"]) in f for f in filenames):
                continue

            tags_str = row.get("tags") or ""
            tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []

            date_str = row.get("created_at", "")
            if date_str:
                try:
                    dt = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
                    date_formatted = dt.strftime("%Y-%m-%d %H:%M:%S")
                except ValueError:
                    date_formatted = date_str
            else:
                date_formatted = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            metadata = {"date": date_formatted, "tags": tags}
            first_line = row["content"].strip().split("\n")[0][:60]
            slug = _sanitize_filename(first_line)
            filename = f"{date_formatted[:10]}-{slug}-migrated{row['id']}.md"

            notes_dir = get_notes_dir()
            filepath = notes_dir / filename
            file_content = _build_frontmatter(metadata, row["content"])
            filepath.write_text(file_content, encoding="utf-8")
            count += 1
        except Exception:
            continue

    return count


def get_notes_count() -> int:
    """Get total number of notes."""
    notes_dir = get_notes_dir()
    return len(list(notes_dir.glob("*.md")))


def ensure_notes_dir() -> Path:
    """Ensure notes directory exists and return it."""
    notes_dir = get_notes_dir()
    notes_dir.mkdir(parents=True, exist_ok=True)
    return notes_dir
