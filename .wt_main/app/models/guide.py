"""Preparedness Guides & Training model backed by MySQL (responza_db.preparedness_resources)."""

from datetime import date, datetime
import os
import re
from urllib.parse import parse_qs, urlparse
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

from app.models.base_model import BaseModel
from app.utils.db import get_db_connection

_URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)


def _matches_magic(header: bytes, ext: str) -> bool:
    """Verify binary file signature matches the declared extension."""
    if ext == "pdf":
        return header.startswith(b"%PDF-")
    if ext == "png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in ("jpg", "jpeg"):
        return header.startswith(b"\xff\xd8\xff")
    if ext == "webp":
        return header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    if ext == "webm":
        return header.startswith(b"\x1a\x45\xdf\xa3")
    if ext in ("mp4", "mov"):
        return b"ftyp" in header[:16]
    return False


class PreparednessGuide(BaseModel):
    """Handles MySQL persistence, filtering, and secure file handling for guides."""

    DISASTER_CATEGORIES = (
        "Earthquake",
        "Flood",
        "Fire",
        "Landslide",
        "Storm and Extreme Weather",
        "Road Accident",
        "General Emergency Preparedness",
    )

    RESOURCE_TYPES = ("Text", "Video", "Infographic")

    ALLOWED_EXTENSIONS = {
        "Text": {"pdf"},
        "Infographic": {"png", "jpg", "jpeg", "webp"},
        "Video": {"mp4", "webm", "mov"},
    }

    MIME_BY_EXT = {
        "pdf": "application/pdf",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "mp4": "video/mp4",
        "webm": "video/webm",
        "mov": "video/quicktime",
    }

    MAX_FILE_SIZE_BY_TYPE = {
        "Text": 15 * 1024 * 1024,        # 15 MB PDF
        "Infographic": 10 * 1024 * 1024, # 10 MB Image
        "Video": 40 * 1024 * 1024,       # 40 MB Video
    }

    @property
    def table(self):
        return "preparedness_resources"

    @classmethod
    def upload_folder(cls) -> str:
        """Return the protected preparedness upload folder outside /static."""
        folder = os.path.join(current_app.root_path, "uploads", "preparedness")
        os.makedirs(folder, exist_ok=True)
        return folder

    @classmethod
    def resolve_safe_file_path(cls, stored_filename: str | None) -> str | None:
        """Resolve a stored filename strictly inside the preparedness upload folder."""
        if not stored_filename:
            return None
        safe_name = os.path.basename(stored_filename)
        if safe_name != stored_filename:
            return None
        base_dir = os.path.realpath(cls.upload_folder())
        full_path = os.path.realpath(os.path.join(base_dir, safe_name))
        if not full_path.startswith(base_dir + os.sep):
            return None
        if not os.path.isfile(full_path):
            return None
        return full_path

    @classmethod
    def delete_stored_file(cls, stored_filename: str | None) -> None:
        """Remove an unused/replaced uploaded file safely."""
        path = cls.resolve_safe_file_path(stored_filename)
        if path:
            try:
                os.remove(path)
            except OSError:
                current_app.logger.warning("Failed to remove replaced file %s", path)

    @classmethod
    def validate_video_url(cls, url: str) -> tuple[bool, str, str | None]:
        cleaned = (url or "").strip()
        if not cleaned:
            return True, "", None
        if len(cleaned) > 1000 or not _URL_RE.match(cleaned):
            return (
                False,
                "",
                "Please provide a valid http:// or https:// video URL.",
            )
        return True, cleaned, None

    @staticmethod
    def to_embed_url(url: str | None) -> str | None:
        """Convert YouTube/Vimeo watch URLs into safe embed URLs when applicable."""
        if not url:
            return None
        parsed = urlparse(url.strip())
        host = parsed.netloc.lower()
        if "youtube.com" in host:
            if parsed.path.startswith("/embed/"):
                return url
            vid = parse_qs(parsed.query).get("v", [None])[0]
            if vid:
                return f"https://www.youtube.com/embed/{vid}"
        if "youtu.be" in host:
            vid = parsed.path.strip("/")
            if vid:
                return f"https://www.youtube.com/embed/{vid}"
        if "vimeo.com" in host and "player.vimeo.com" not in host:
            vid = parsed.path.strip("/").split("/")[-1]
            if vid.isdigit():
                return f"https://player.vimeo.com/video/{vid}"
        return None

    @staticmethod
    def parse_text_sections(content: str | None) -> list[dict]:
        """Convert plain/markdown-style text guide content into structured blocks."""
        blocks = []
        current_list = []

        def _flush_list():
            nonlocal current_list
            if current_list:
                blocks.append({"kind": "steps", "steps": current_list})
                current_list = []

        for raw in (content or "").splitlines():
            line = raw.strip()
            if not line:
                _flush_list()
                continue

            if line.startswith("#"):
                _flush_list()
                blocks.append({"kind": "heading", "text": line.lstrip("#").strip()})
            elif len(line) <= 75 and line.endswith(":"):
                _flush_list()
                blocks.append({"kind": "heading", "text": line[:-1].strip()})
            elif re.match(r"^(\d+[.)]|[-*])\s+", line):
                step_text = re.sub(r"^(\d+[.)]|[-*])\s+", "", line).strip()
                current_list.append(step_text)
            else:
                _flush_list()
                blocks.append({"kind": "paragraph", "text": line})

        _flush_list()
        return blocks

    @classmethod
    def validate_upload(cls, file_storage, resource_type: str) -> dict | None:
        """Validate and store an uploaded file securely on disk."""
        if not file_storage or not file_storage.filename:
            return None

        original_name = secure_filename(file_storage.filename)
        if not original_name or "." not in original_name:
            raise ValueError("Invalid uploaded filename.")

        ext = original_name.rsplit(".", 1)[1].lower()
        allowed = cls.ALLOWED_EXTENSIONS.get(resource_type, set())
        if ext not in allowed:
            allowed_str = ", ".join(sorted(e.upper() for e in allowed))
            raise ValueError(
                f"Invalid file type for {resource_type} resource. Allowed formats: {allowed_str}."
            )

        file_storage.seek(0, os.SEEK_END)
        file_size = file_storage.tell()
        file_storage.seek(0)

        if file_size <= 0:
            raise ValueError("Uploaded file cannot be empty.")

        max_size = cls.MAX_FILE_SIZE_BY_TYPE.get(resource_type, 10 * 1024 * 1024)
        if file_size > max_size:
            max_mb = max_size // (1024 * 1024)
            raise ValueError(
                f"File exceeds the maximum allowed size of {max_mb} MB for {resource_type}."
            )

        header = file_storage.read(32)
        file_storage.seek(0)
        if not _matches_magic(header, ext):
            raise ValueError(
                f"The uploaded file content does not match a valid .{ext} file."
            )

        unique_name = f"{uuid.uuid4().hex}.{ext}"
        dest_path = os.path.join(cls.upload_folder(), unique_name)
        file_storage.save(dest_path)

        return {
            "file_path": unique_name,
            "original_filename": original_name[:255],
            "mime_type": cls.MIME_BY_EXT.get(ext, "application/octet-stream"),
            "file_size": file_size,
        }

    @classmethod
    def validate_metadata(
        cls,
        title: str,
        description: str,
        disaster_type: str,
        resource_type: str,
        content: str,
        upload_date_str: str,
        has_file: bool,
    ):
        """Validate resource metadata and format-specific requirements."""
        clean_title = (title or "").strip()
        clean_desc = (description or "").strip()
        clean_disaster = (disaster_type or "").strip()
        clean_type = (resource_type or "").strip()
        clean_content = (content or "").strip()

        if len(clean_title) < 3 or len(clean_title) > 160:
            return False, None, "Resource title must be between 3 and 160 characters."

        if len(clean_desc) < 10 or len(clean_desc) > 600:
            return False, None, "Description must be between 10 and 600 characters."

        if clean_disaster not in cls.DISASTER_CATEGORIES:
            return False, None, "Please select a valid disaster category."

        if clean_type not in cls.RESOURCE_TYPES:
            return False, None, "Please select a valid resource format (Text, Video, or Infographic)."

        if upload_date_str:
            try:
                parsed_date = datetime.strptime(upload_date_str.strip(), "%Y-%m-%d").date()
            except ValueError:
                return False, None, "Upload date must be in YYYY-MM-DD format."
        else:
            parsed_date = date.today()

        if clean_type == "Text":
            if len(clean_content) < 20 and not has_file:
                return (
                    False,
                    None,
                    "Text guides require written instructions (at least 20 characters) or an uploaded PDF.",
                )
        elif clean_type == "Video":
            url_ok, clean_content, url_err = cls.validate_video_url(clean_content)
            if not url_ok:
                return False, None, url_err
            if not clean_content and not has_file:
                return (
                    False,
                    None,
                    "Video resources require either an uploaded video file or a valid video URL.",
                )
        elif clean_type == "Infographic":
            if not has_file:
                return (
                    False,
                    None,
                    "Infographic resources require uploading an image file (PNG, JPG, or WEBP).",
                )

        return (
            True,
            {
                "title": clean_title,
                "description": clean_desc,
                "disaster_type": clean_disaster,
                "resource_type": clean_type,
                "content": clean_content or None,
                "upload_date": parsed_date,
            },
            None,
        )

    @staticmethod
    def list_resources(
        disaster_type: str = "",
        resource_type: str = "",
        search: str = "",
    ) -> list[dict]:
        """List preparedness resources from MySQL filtered by category, format, and search."""
        where_clauses = []
        params = []

        clean_disaster = (disaster_type or "").strip()
        if clean_disaster and clean_disaster != "all":
            where_clauses.append("pr.disaster_type = %s")
            params.append(clean_disaster)

        clean_format = (resource_type or "").strip()
        if clean_format and clean_format != "all":
            where_clauses.append("pr.resource_type = %s")
            params.append(clean_format)

        clean_search = (search or "").strip()
        if clean_search:
            like = f"%{clean_search}%"
            where_clauses.append(
                "(pr.title LIKE %s OR pr.description LIKE %s OR pr.disaster_type LIKE %s OR COALESCE(pr.content, '') LIKE %s)"
            )
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        sql = f"""
            SELECT pr.*, u.full_name AS author_name
            FROM preparedness_resources pr
            LEFT JOIN users u ON u.id = pr.uploaded_by
            {where_sql}
            ORDER BY pr.upload_date DESC, pr.id DESC
        """

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(sql, tuple(params))
                return list(cursor.fetchall())
        finally:
            connection.close()

    @staticmethod
    def find_by_id(guide_id: int) -> dict | None:
        """Fetch a single preparedness resource by ID."""
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT pr.*, u.full_name AS author_name
                    FROM preparedness_resources pr
                    LEFT JOIN users u ON u.id = pr.uploaded_by
                    WHERE pr.id = %s
                    LIMIT 1
                    """,
                    (guide_id,),
                )
                return cursor.fetchone()
        finally:
            connection.close()

    @classmethod
    def create(
        cls,
        title: str,
        description: str,
        disaster_type: str,
        resource_type: str,
        content: str | None,
        upload_date: date,
        uploaded_by: int,
        file_meta: dict | None = None,
    ) -> dict:
        """Insert a new preparedness resource into MySQL."""
        file_meta = file_meta or {}
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO preparedness_resources (
                        title,
                        description,
                        disaster_type,
                        resource_type,
                        content,
                        file_path,
                        original_filename,
                        mime_type,
                        file_size,
                        uploaded_by,
                        upload_date
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        title,
                        description,
                        disaster_type,
                        resource_type,
                        content,
                        file_meta.get("file_path"),
                        file_meta.get("original_filename"),
                        file_meta.get("mime_type"),
                        file_meta.get("file_size"),
                        uploaded_by,
                        upload_date,
                    ),
                )
                new_id = cursor.lastrowid
            connection.commit()
            return cls.find_by_id(new_id)
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @classmethod
    def update(
        cls,
        guide_id: int,
        title: str,
        description: str,
        disaster_type: str,
        resource_type: str,
        content: str | None,
        upload_date: date,
        file_meta: dict | None = None,
        clear_file: bool = False,
    ) -> dict | None:
        """Update an existing preparedness resource in MySQL."""
        existing = cls.find_by_id(guide_id)
        if not existing:
            return None

        old_file = existing.get("file_path")

        if file_meta:
            next_file = file_meta.get("file_path")
            next_orig = file_meta.get("original_filename")
            next_mime = file_meta.get("mime_type")
            next_size = file_meta.get("file_size")
        elif clear_file:
            next_file = None
            next_orig = None
            next_mime = None
            next_size = None
        else:
            next_file = existing.get("file_path")
            next_orig = existing.get("original_filename")
            next_mime = existing.get("mime_type")
            next_size = existing.get("file_size")

        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE preparedness_resources
                    SET title = %s,
                        description = %s,
                        disaster_type = %s,
                        resource_type = %s,
                        content = %s,
                        file_path = %s,
                        original_filename = %s,
                        mime_type = %s,
                        file_size = %s,
                        upload_date = %s
                    WHERE id = %s
                    """,
                    (
                        title,
                        description,
                        disaster_type,
                        resource_type,
                        content,
                        next_file,
                        next_orig,
                        next_mime,
                        next_size,
                        upload_date,
                        guide_id,
                    ),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        if old_file and (file_meta or clear_file) and old_file != next_file:
            cls.delete_stored_file(old_file)

        return cls.find_by_id(guide_id)
