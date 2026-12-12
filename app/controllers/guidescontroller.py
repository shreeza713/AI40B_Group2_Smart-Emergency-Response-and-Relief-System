"""Preparedness Guides & Training controllers (/guides and /guides/admin)."""

from collections import OrderedDict
from datetime import date
import io
import os
import re

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from flask.views import MethodView
from werkzeug.utils import secure_filename

from app.models.guide import PreparednessGuide
from app.utils.auth_guards import admin_required, login_required
from app.utils.pdf_generator import build_guide_pdf


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return slug[:60] or "preparedness-guide"


def _is_downloadable(guide: dict) -> bool:
    if guide.get("resource_type") == "Text":
        return True
    return bool(PreparednessGuide.resolve_safe_file_path(guide.get("file_path")))


class GuidesListView(MethodView):
    """Display preparedness guides & training grouped by disaster category."""

    decorators = [login_required]

    def get(self):
        selected_category = request.args.get("category", "all").strip()
        selected_format = request.args.get("format", "all").strip()
        search_query = request.args.get("q", "").strip()

        resources = []
        try:
            resources = PreparednessGuide.list_resources(
                disaster_type=selected_category,
                resource_type=selected_format,
                search=search_query,
            )
        except Exception:
            current_app.logger.exception("Failed to load preparedness resources")
            flash(
                "Unable to load preparedness resources from the database right now.",
                "error",
            )

        grouped = OrderedDict()
        for category in PreparednessGuide.DISASTER_CATEGORIES:
            grouped[category] = []

        for item in resources:
            item["is_downloadable"] = _is_downloadable(item)
            cat = item.get("disaster_type") or "General Emergency Preparedness"
            grouped.setdefault(cat, []).append(item)

        # Keep only populated categories when filters/search are active.
        if selected_category != "all" or selected_format != "all" or search_query:
            grouped = OrderedDict(
                (cat, items) for cat, items in grouped.items() if items
            )

        return render_template(
            "guides.html",
            active_nav="guides",
            categories=PreparednessGuide.DISASTER_CATEGORIES,
            resource_types=PreparednessGuide.RESOURCE_TYPES,
            grouped_resources=grouped,
            total_count=len(resources),
            selected_category=selected_category,
            selected_format=selected_format,
            search_query=search_query,
        )


class GuideDetailView(MethodView):
    """Display one preparedness guide (Text, Video, or Infographic)."""

    decorators = [login_required]

    def get(self, guide_id: int):
        guide = PreparednessGuide.find_by_id(guide_id)
        if not guide:
            abort(404)

        has_file = bool(PreparednessGuide.resolve_safe_file_path(guide.get("file_path")))
        text_sections = (
            PreparednessGuide.parse_text_sections(guide.get("content"))
            if guide.get("resource_type") == "Text"
            else []
        )
        embed_url = (
            PreparednessGuide.to_embed_url(guide.get("content"))
            if guide.get("resource_type") == "Video"
            else None
        )

        return render_template(
            "guide_detail.html",
            active_nav="guides",
            guide=guide,
            has_file=has_file,
            is_downloadable=_is_downloadable(guide),
            text_sections=text_sections,
            embed_url=embed_url,
        )


class GuideMediaView(MethodView):
    """Serve uploaded infographic images and training videos to authenticated users."""

    decorators = [login_required]

    def get(self, guide_id: int):
        guide = PreparednessGuide.find_by_id(guide_id)
        if not guide:
            abort(404)

        stored_name = guide.get("file_path")
        safe_path = PreparednessGuide.resolve_safe_file_path(stored_name)
        if not safe_path:
            abort(404)

        return send_from_directory(
            PreparednessGuide.upload_folder(),
            stored_name,
            mimetype=guide.get("mime_type"),
            as_attachment=False,
            conditional=True,
        )


class GuideDownloadView(MethodView):
    """Download preparedness resources safely for offline use."""

    decorators = [login_required]

    def get(self, guide_id: int):
        guide = PreparednessGuide.find_by_id(guide_id)
        if not guide:
            abort(404)

        stored_name = guide.get("file_path")
        safe_path = PreparednessGuide.resolve_safe_file_path(stored_name)

        if safe_path:
            ext = os.path.splitext(stored_name)[1].lower()
            download_name = secure_filename(f"{_slugify(guide.get('title'))}{ext}")
            if not download_name:
                download_name = guide.get("original_filename") or stored_name
            return send_from_directory(
                PreparednessGuide.upload_folder(),
                stored_name,
                mimetype=guide.get("mime_type"),
                as_attachment=True,
                download_name=download_name,
            )

        if guide.get("resource_type") == "Text":
            pdf_bytes = build_guide_pdf(guide)
            filename = f"{_slugify(guide.get('title'))}.pdf"
            return send_file(
                io.BytesIO(pdf_bytes),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=filename,
            )

        flash(
            "This resource does not have an offline downloadable file attached.",
            "error",
        )
        return redirect(url_for("guides.detail", guide_id=guide_id))


class AdminGuidesView(MethodView):
    """Admin Resource Management listing with search and category/format filters."""

    decorators = [admin_required]

    def get(self):
        selected_category = request.args.get("category", "all").strip()
        selected_format = request.args.get("format", "all").strip()
        search_query = request.args.get("q", "").strip()

        resources = []
        try:
            resources = PreparednessGuide.list_resources(
                disaster_type=selected_category,
                resource_type=selected_format,
                search=search_query,
            )
        except Exception:
            current_app.logger.exception("Failed to load admin preparedness table")
            flash("Unable to load preparedness resources from MySQL.", "error")

        for item in resources:
            item["has_file"] = bool(
                PreparednessGuide.resolve_safe_file_path(item.get("file_path"))
            )

        return render_template(
            "admin_guides.html",
            active_nav="guides",
            categories=PreparednessGuide.DISASTER_CATEGORIES,
            resource_types=PreparednessGuide.RESOURCE_TYPES,
            resources=resources,
            selected_category=selected_category,
            selected_format=selected_format,
            search_query=search_query,
        )


class AdminGuideCreateView(MethodView):
    """Admin interface to create a new preparedness resource."""

    decorators = [admin_required]

    def _render(self, form_data=None, status=200):
        return (
            render_template(
                "admin_guide_form.html",
                active_nav="guides",
                mode="create",
                guide=None,
                categories=PreparednessGuide.DISASTER_CATEGORIES,
                resource_types=PreparednessGuide.RESOURCE_TYPES,
                form_data=form_data
                or {"upload_date": date.today().isoformat(), "resource_type": "Text"},
            ),
            status,
        )

    def get(self):
        return self._render()

    def post(self):
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        disaster_type = request.form.get("disaster_type", "").strip()
        resource_type = request.form.get("resource_type", "").strip()
        content = request.form.get("content", "").strip()
        upload_date_str = request.form.get("upload_date", "").strip()
        uploaded_file = request.files.get("resource_file")
        has_file = bool(uploaded_file and uploaded_file.filename)

        form_data = {
            "title": title,
            "description": description,
            "disaster_type": disaster_type,
            "resource_type": resource_type,
            "content": content,
            "upload_date": upload_date_str or date.today().isoformat(),
        }

        valid, cleaned, err_msg = PreparednessGuide.validate_metadata(
            title=title,
            description=description,
            disaster_type=disaster_type,
            resource_type=resource_type,
            content=content,
            upload_date_str=upload_date_str,
            has_file=has_file,
        )
        if not valid:
            flash(err_msg, "error")
            return self._render(form_data=form_data, status=400)

        file_meta = None
        try:
            if has_file:
                file_meta = PreparednessGuide.validate_upload(
                    uploaded_file, cleaned["resource_type"]
                )

            created = PreparednessGuide.create(
                title=cleaned["title"],
                description=cleaned["description"],
                disaster_type=cleaned["disaster_type"],
                resource_type=cleaned["resource_type"],
                content=cleaned["content"],
                upload_date=cleaned["upload_date"],
                uploaded_by=session["user_id"],
                file_meta=file_meta,
            )

            flash(
                f"Preparedness resource '{created['title']}' added successfully.",
                "success",
            )
            return redirect(url_for("guides.admin_manage"))

        except ValueError as val_err:
            flash(str(val_err), "error")
            return self._render(form_data=form_data, status=400)
        except Exception:
            if file_meta and file_meta.get("file_path"):
                PreparednessGuide.delete_stored_file(file_meta["file_path"])
            current_app.logger.exception("Failed to create preparedness resource")
            flash(
                "Unable to save the preparedness resource to MySQL. Please try again.",
                "error",
            )
            return self._render(form_data=form_data, status=503)


class AdminGuideEditView(MethodView):
    """Admin interface to edit an existing preparedness resource and replace files."""

    decorators = [admin_required]

    def _render(self, guide, form_data=None, status=200):
        defaults = {
            "title": guide.get("title", ""),
            "description": guide.get("description", ""),
            "disaster_type": guide.get("disaster_type", ""),
            "resource_type": guide.get("resource_type", "Text"),
            "content": guide.get("content") or "",
            "upload_date": str(guide.get("upload_date") or date.today().isoformat()),
        }
        return (
            render_template(
                "admin_guide_form.html",
                active_nav="guides",
                mode="edit",
                guide=guide,
                has_existing_file=bool(
                    PreparednessGuide.resolve_safe_file_path(guide.get("file_path"))
                ),
                categories=PreparednessGuide.DISASTER_CATEGORIES,
                resource_types=PreparednessGuide.RESOURCE_TYPES,
                form_data=form_data or defaults,
            ),
            status,
        )

    def get(self, guide_id: int):
        guide = PreparednessGuide.find_by_id(guide_id)
        if not guide:
            abort(404)
        return self._render(guide)

    def post(self, guide_id: int):
        guide = PreparednessGuide.find_by_id(guide_id)
        if not guide:
            abort(404)

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        disaster_type = request.form.get("disaster_type", "").strip()
        resource_type = request.form.get("resource_type", "").strip()
        content = request.form.get("content", "").strip()
        upload_date_str = request.form.get("upload_date", "").strip()
        uploaded_file = request.files.get("resource_file")
        has_new_file = bool(uploaded_file and uploaded_file.filename)

        existing_file_valid = bool(
            PreparednessGuide.resolve_safe_file_path(guide.get("file_path"))
        )
        # If switching resource format (e.g. Text -> Infographic), require compatible file
        same_format = resource_type == guide.get("resource_type")
        has_compatible_file = has_new_file or (existing_file_valid and same_format)

        form_data = {
            "title": title,
            "description": description,
            "disaster_type": disaster_type,
            "resource_type": resource_type,
            "content": content,
            "upload_date": upload_date_str or str(guide.get("upload_date")),
        }

        valid, cleaned, err_msg = PreparednessGuide.validate_metadata(
            title=title,
            description=description,
            disaster_type=disaster_type,
            resource_type=resource_type,
            content=content,
            upload_date_str=upload_date_str,
            has_file=has_compatible_file,
        )
        if not valid:
            flash(err_msg, "error")
            return self._render(guide, form_data=form_data, status=400)

        file_meta = None
        try:
            if has_new_file:
                file_meta = PreparednessGuide.validate_upload(
                    uploaded_file, cleaned["resource_type"]
                )

            clear_file = (not same_format) and (not has_new_file)

            updated = PreparednessGuide.update(
                guide_id=guide_id,
                title=cleaned["title"],
                description=cleaned["description"],
                disaster_type=cleaned["disaster_type"],
                resource_type=cleaned["resource_type"],
                content=cleaned["content"],
                upload_date=cleaned["upload_date"],
                file_meta=file_meta,
                clear_file=clear_file,
            )

            flash(
                f"Preparedness resource '{updated['title']}' updated successfully.",
                "success",
            )
            return redirect(url_for("guides.admin_manage"))

        except ValueError as val_err:
            flash(str(val_err), "error")
            return self._render(guide, form_data=form_data, status=400)
        except Exception:
            if file_meta and file_meta.get("file_path"):
                PreparednessGuide.delete_stored_file(file_meta["file_path"])
            current_app.logger.exception("Failed to update preparedness resource")
            flash(
                "Unable to update the preparedness resource in MySQL. Please try again.",
                "error",
            )
            return self._render(guide, form_data=form_data, status=503)
