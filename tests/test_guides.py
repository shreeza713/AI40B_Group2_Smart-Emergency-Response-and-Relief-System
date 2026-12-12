"""Automated tests for User Story 4.4: Access Preparedness Guides & Training."""

import io
import os
import uuid

import pytest

from app import create_app
from app.models.guide import PreparednessGuide
from app.models.user import User
from app.utils.db import get_db_connection

# Minimal valid binary headers/samples for upload validation
VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01\xf6\x178U"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)
VALID_MP4_BYTES = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom\x00\x00\x00\x08free"
VALID_PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


@pytest.fixture()
def app():
    application = create_app(testing=True)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def guides_test_env(app):
    """Create isolated test admin & regular user accounts and clean up guides/files/users."""
    suffix = uuid.uuid4().hex[:8]
    admin_email = f"guide_admin_{suffix}@example.com"
    admin_pw = "AdminGuide@123"
    user_email = f"guide_user_{suffix}@example.com"
    user_pw = "UserGuide@123"
    digits = str(int(suffix, 16))[:10].ljust(10, "4")

    app.config["ADMIN_EMAIL"] = admin_email
    app.config["ADMIN_PASSWORD"] = admin_pw

    with app.app_context():
        admin_row = User.ensure_admin_account(
            email=admin_email,
            full_name=f"Guide Admin {suffix}",
            password=admin_pw,
        )
        user_id = User.create(
            full_name=f"Guide User {suffix}",
            email=user_email,
            phone=f"96{digits[:8]}",
            password=user_pw,
            role="user",
            is_verified=1,
        )

    created_guide_ids = []

    yield {
        "admin_id": admin_row["id"],
        "admin_email": admin_email,
        "admin_pw": admin_pw,
        "user_id": user_id,
        "user_email": user_email,
        "user_pw": user_pw,
        "created_guide_ids": created_guide_ids,
    }

    with app.app_context():
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id, file_path FROM preparedness_resources WHERE uploaded_by = %s",
                    (admin_row["id"],),
                )
                for row in cursor.fetchall():
                    if row.get("file_path"):
                        PreparednessGuide.delete_stored_file(row["file_path"])
                cursor.execute(
                    "DELETE FROM preparedness_resources WHERE uploaded_by = %s",
                    (admin_row["id"],),
                )
                for gid in created_guide_ids:
                    cursor.execute(
                        "DELETE FROM preparedness_resources WHERE id = %s", (gid,)
                    )
                cursor.execute(
                    "DELETE FROM users WHERE LOWER(TRIM(email)) IN (%s, %s) AND id != 1",
                    (admin_email.lower(), user_email.lower()),
                )
            conn.commit()
        finally:
            conn.close()


def _login_admin(client, env):
    resp = client.post(
        "/admin/login",
        data={"email": env["admin_email"], "password": env["admin_pw"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Admin panel" in resp.data


def _login_user(client, env):
    resp = client.post(
        "/login",
        data={"identity": env["user_email"], "password": env["user_pw"]},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Emergency Operations Overview" in resp.data


def test_guides_authentication_and_admin_access_control(client, guides_test_env):
    # Unauthenticated access redirected
    assert client.get("/guides").headers["Location"].endswith("/login")
    assert client.get("/guides/1").headers["Location"].endswith("/login")
    assert client.get("/guides/1/download").headers["Location"].endswith("/login")
    assert client.get("/guides/admin").headers["Location"].endswith("/admin/login")
    assert client.get("/guides/admin/add").headers["Location"].endswith("/admin/login")

    # Regular user blocked from admin guide management (GET and POST)
    _login_user(client, guides_test_env)
    resp_admin_list = client.get("/guides/admin", follow_redirects=True)
    assert b"not authorized to access the admin dashboard" in resp_admin_list.data

    resp_admin_post = client.post(
        "/guides/admin/add",
        data={
            "title": "Unauthorized Guide",
            "description": "Regular users must not be able to publish guides.",
            "disaster_type": "Fire",
            "resource_type": "Text",
            "content": "1. Unauthorized content should never be saved.",
            "upload_date": "2026-12-12",
        },
        follow_redirects=True,
    )
    assert b"not authorized to access the admin dashboard" in resp_admin_post.data


def test_admin_invalid_uploads_rejected(app, client, guides_test_env):
    _login_admin(client, guides_test_env)

    # Disguised non-PNG file uploaded as Infographic
    resp_fake_png = client.post(
        "/guides/admin/add",
        data={
            "title": "Fake Infographic",
            "description": "Attempting to upload invalid binary as PNG image.",
            "disaster_type": "Flood",
            "resource_type": "Infographic",
            "upload_date": "2026-12-12",
            "resource_file": (io.BytesIO(b"<script>alert(1)</script>"), "bad.png"),
        },
        content_type="multipart/form-data",
    )
    assert resp_fake_png.status_code == 400
    assert b"does not match a valid .png" in resp_fake_png.data

    # Wrong extension (.exe)
    resp_exe = client.post(
        "/guides/admin/add",
        data={
            "title": "Bad File Extension",
            "description": "Attempting to upload disallowed executable extension.",
            "disaster_type": "Fire",
            "resource_type": "Infographic",
            "upload_date": "2026-12-12",
            "resource_file": (io.BytesIO(VALID_PNG_BYTES), "malware.exe"),
        },
        content_type="multipart/form-data",
    )
    assert resp_exe.status_code == 400
    assert b"Invalid file type" in resp_exe.data

    # Unsafe javascript: video URL rejected
    resp_bad_url = client.post(
        "/guides/admin/add",
        data={
            "title": "Bad Video URL",
            "description": "Attempting to submit an unsafe javascript video URL.",
            "disaster_type": "Fire",
            "resource_type": "Video",
            "content": "javascript:alert(1)",
            "upload_date": "2026-12-12",
        },
    )
    assert resp_bad_url.status_code == 400
    assert b"valid http:// or https:// video URL" in resp_bad_url.data


def test_full_preparedness_guides_lifecycle(app, client, guides_test_env):
    _login_admin(client, guides_test_env)

    # 1. Admin adds a Text guide (Earthquake) with step-by-step instructions
    resp_text = client.post(
        "/guides/admin/add",
        data={
            "title": "Earthquake Drop Cover Hold Guide",
            "description": "Step-by-step earthquake response actions for indoor safety.",
            "disaster_type": "Earthquake",
            "resource_type": "Text",
            "content": "# During Shaking\n1. Drop to your hands and knees.\n2. Cover your head and neck.\n3. Hold on until shaking stops.",
            "upload_date": "2026-12-10",
        },
        follow_redirects=True,
    )
    assert resp_text.status_code == 200
    assert b"added successfully" in resp_text.data

    # 2. Admin adds an Infographic (Flood) with valid PNG
    resp_info = client.post(
        "/guides/admin/add",
        data={
            "title": "Flood Evacuation Checklist",
            "description": "Visual flood readiness checklist and emergency kit poster.",
            "disaster_type": "Flood",
            "resource_type": "Infographic",
            "upload_date": "2026-12-11",
            "resource_file": (io.BytesIO(VALID_PNG_BYTES), "flood_poster.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp_info.status_code == 200
    assert b"added successfully" in resp_info.data

    # 3. Admin adds a downloadable Video (Fire) with valid MP4
    resp_video_file = client.post(
        "/guides/admin/add",
        data={
            "title": "Fire Extinguisher Training",
            "description": "PASS method video training for household fire safety.",
            "disaster_type": "Fire",
            "resource_type": "Video",
            "upload_date": "2026-12-12",
            "resource_file": (io.BytesIO(VALID_MP4_BYTES), "pass_training.mp4"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp_video_file.status_code == 200
    assert b"added successfully" in resp_video_file.data

    # 4. Admin adds a linked Video (Storm and Extreme Weather)
    resp_video_link = client.post(
        "/guides/admin/add",
        data={
            "title": "Storm Shelter Briefing",
            "description": "Video briefing on preparing windows and power backups before storms.",
            "disaster_type": "Storm and Extreme Weather",
            "resource_type": "Video",
            "content": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "upload_date": "2026-12-12",
        },
        follow_redirects=True,
    )
    assert resp_video_link.status_code == 200

    with app.app_context():
        all_rows = PreparednessGuide.list_resources()
        by_title = {r["title"]: r for r in all_rows}
        text_guide = by_title["Earthquake Drop Cover Hold Guide"]
        info_guide = by_title["Flood Evacuation Checklist"]
        video_file_guide = by_title["Fire Extinguisher Training"]
        video_link_guide = by_title["Storm Shelter Briefing"]
        guides_test_env["created_guide_ids"].extend(
            [text_guide["id"], info_guide["id"], video_file_guide["id"], video_link_guide["id"]]
        )

    # 5. Admin updates the Text guide (change category -> Landslide, update title)
    resp_edit = client.post(
        f"/guides/admin/{text_guide['id']}/edit",
        data={
            "title": "Earthquake & Landslide Safety Guide",
            "description": "Updated instructions covering earthquake and post-quake landslide risks.",
            "disaster_type": "Landslide",
            "resource_type": "Text",
            "content": "# Immediate Actions\n1. Move away from steep slopes.\n2. Follow evacuation alerts.",
            "upload_date": "2026-12-12",
        },
        follow_redirects=True,
    )
    assert resp_edit.status_code == 200
    assert b"updated successfully" in resp_edit.data

    with app.app_context():
        updated_row = PreparednessGuide.find_by_id(text_guide["id"])
        assert updated_row["disaster_type"] == "Landslide"
        assert updated_row["title"] == "Earthquake & Landslide Safety Guide"

    # Admin table search/filter
    resp_admin_filter = client.get("/guides/admin?category=Landslide&q=Slope")
    assert resp_admin_filter.status_code == 200
    assert b"Earthquake &amp; Landslide Safety Guide" in resp_admin_filter.data

    # Log out admin and log in as regular user
    client.post("/admin/logout", follow_redirects=True)
    _login_user(client, guides_test_env)

    # Regular user browses user dashboard: Structured Report removed, Guides card added
    resp_dash = client.get("/dashboard")
    assert resp_dash.status_code == 200
    assert b"Submit Structured Emergency Report" not in resp_dash.data
    assert b"Access Preparedness Guides &amp; Training" in resp_dash.data
    assert b'href="/guides/"' in resp_dash.data

    # 6. User browses categorized /guides page, filters, and searches
    resp_all = client.get("/guides")
    assert resp_all.status_code == 200
    assert b"Earthquake &amp; Landslide Safety Guide" in resp_all.data
    assert b"Flood Evacuation Checklist" in resp_all.data
    assert b"Fire Extinguisher Training" in resp_all.data
    assert b"Storm Shelter Briefing" in resp_all.data

    resp_cat = client.get("/guides?category=Flood")
    assert b"Flood Evacuation Checklist" in resp_cat.data
    assert b"Fire Extinguisher Training" not in resp_cat.data

    resp_fmt = client.get("/guides?format=Video")
    assert b"Fire Extinguisher Training" in resp_fmt.data
    assert b"Flood Evacuation Checklist" not in resp_fmt.data

    resp_search = client.get("/guides?q=Extinguisher")
    assert b"Fire Extinguisher Training" in resp_search.data
    assert b"Flood Evacuation Checklist" not in resp_search.data

    # 7. User opens Text, Video, and Infographic detail pages
    detail_text = client.get(f"/guides/{text_guide['id']}")
    assert detail_text.status_code == 200
    assert b"<ol class=\"guide-steps-list\">" in detail_text.data
    assert b"Move away from steep slopes." in detail_text.data

    detail_video_file = client.get(f"/guides/{video_file_guide['id']}")
    assert detail_video_file.status_code == 200
    assert f"/guides/{video_file_guide['id']}/media".encode() in detail_video_file.data

    detail_video_link = client.get(f"/guides/{video_link_guide['id']}")
    assert detail_video_link.status_code == 200
    assert b"https://www.youtube.com/embed/dQw4w9WgXcQ" in detail_video_link.data

    detail_info = client.get(f"/guides/{info_guide['id']}")
    assert detail_info.status_code == 200
    assert f"/guides/{info_guide['id']}/media".encode() in detail_info.data

    media_info = client.get(f"/guides/{info_guide['id']}/media")
    assert media_info.status_code == 200
    assert media_info.data == VALID_PNG_BYTES

    # 8. User downloads PDF text guide, PNG infographic, and MP4 video for offline use
    dl_pdf = client.get(f"/guides/{text_guide['id']}/download")
    assert dl_pdf.status_code == 200
    assert dl_pdf.mimetype == "application/pdf"
    assert "attachment" in dl_pdf.headers.get("Content-Disposition", "")
    assert dl_pdf.data.startswith(b"%PDF-1.4")
    assert b"%%EOF" in dl_pdf.data

    dl_img = client.get(f"/guides/{info_guide['id']}/download")
    assert dl_img.status_code == 200
    assert "attachment" in dl_img.headers.get("Content-Disposition", "")
    assert dl_img.data == VALID_PNG_BYTES

    dl_vid = client.get(f"/guides/{video_file_guide['id']}/download")
    assert dl_vid.status_code == 200
    assert "attachment" in dl_vid.headers.get("Content-Disposition", "")
    assert dl_vid.data == VALID_MP4_BYTES

    # Original files must remain intact on disk after downloads
    with app.app_context():
        assert os.path.isfile(PreparednessGuide.resolve_safe_file_path(info_guide["file_path"]))
        assert os.path.isfile(PreparednessGuide.resolve_safe_file_path(video_file_guide["file_path"]))

    # Link-only video without downloadable file handles download request cleanly
    dl_link = client.get(f"/guides/{video_link_guide['id']}/download", follow_redirects=True)
    assert dl_link.status_code == 200
    assert b"does not have an offline downloadable file" in dl_link.data
