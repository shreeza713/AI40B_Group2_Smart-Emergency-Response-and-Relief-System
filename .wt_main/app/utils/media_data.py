import os
from datetime import datetime
from uuid import uuid4

from werkzeug.utils import secure_filename

from app.utils.sos_data import DEFAULT_LOCATION, TYPE_LABELS

REPORTS = {}

PHOTO_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
VIDEO_EXTENSIONS = {"mp4", "webm", "mov", "m4v"}

MAX_PHOTOS = 3
MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_VIDEO_BYTES = 25 * 1024 * 1024


def extension_of(filename):
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def kind_of(filename):
    ext = extension_of(filename)
    if ext in PHOTO_EXTENSIONS:
        return "photo"
    if ext in VIDEO_EXTENSIONS:
        return "video"
    return None


def human_size(num_bytes):
    if num_bytes >= 1024 * 1024:
        return "%.1f MB" % (num_bytes / (1024 * 1024))
    return "%d KB" % max(1, num_bytes // 1024)


def check_files(files):
    photos = [f for f in files if kind_of(f.filename) == "photo"]
    videos = [f for f in files if kind_of(f.filename) == "video"]
    rejected = len(files) - len(photos) - len(videos)

    if rejected:
        return None, "That file type is not allowed. Use JPG, PNG or WEBP photos, or an MP4, WEBM or MOV video."
    if not photos and not videos:
        return None, "Choose at least one photo or video to attach."
    if videos and (len(videos) > 1 or photos):
        return None, "Attach up to 3 photos or exactly 1 short video, not both."
    if len(photos) > MAX_PHOTOS:
        return None, "Up to 3 photos per report."
    for f in photos:
        if f.content_length and f.content_length > MAX_PHOTO_BYTES:
            return None, "Each photo must be 10 MB or smaller."
    for f in videos:
        if f.content_length and f.content_length > MAX_VIDEO_BYTES:
            return None, "The video must be 25 MB or smaller."
    return photos + videos, None


def save_media(files, upload_folder, compressed_names):
    saved = []
    for f in files:
        name = "%s-%s" % (uuid4().hex[:8], secure_filename(f.filename))
        path = os.path.join(upload_folder, name)
        f.save(path)
        size = f.content_length or os.path.getsize(path)
        saved.append({
            "kind": kind_of(f.filename),
            "filename": name,
            "size": human_size(size),
            "compressed": f.filename in compressed_names,
        })
    return saved


def create_report(etype, description, media):
    if etype not in TYPE_LABELS:
        etype = "not-sure"

    ref = uuid4().hex[:8].upper()
    report = {
        "ref": ref,
        "type_label": TYPE_LABELS[etype],
        "description": description.strip(),
        "place": DEFAULT_LOCATION["place"],
        "lat": DEFAULT_LOCATION["lat"],
        "lng": DEFAULT_LOCATION["lng"],
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "media": media,
    }
    REPORTS[ref] = report
    return report


def sorted_reports():
    return sorted(REPORTS.values(), key=lambda r: r["time"], reverse=True)
