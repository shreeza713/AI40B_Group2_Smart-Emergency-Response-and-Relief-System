"""Step-by-step First-Aid Guidance controllers (/first-aid and /first-aid/<slug>)."""

from flask import abort, current_app, g, render_template, request, session
from flask.views import MethodView

from app.models.first_aid import FirstAidGuide
from app.models.guide import PreparednessGuide
from app.utils.auth_guards import login_required
from app.utils.safety_data import SafetyData
from app.utils.translations import LANGUAGE_COOKIE_NAME, normalize_language


def _active_lang() -> str:
    return normalize_language(
        getattr(g, "current_lang", None)
        or session.get("lang")
        or request.cookies.get(LANGUAGE_COOKIE_NAME)
    )


class FirstAidListView(MethodView):
    """Display the 7 first-aid emergency categories with safety notice and emergency help."""

    decorators = [login_required]

    def get(self):
        lang = _active_lang()
        search_query = request.args.get("q", "").strip()
        categories = FirstAidGuide.list_categories(lang=lang, search=search_query)

        return render_template(
            "first_aid.html",
            active_nav="first_aid",
            categories=categories,
            search_query=search_query,
            services=SafetyData.EMERGENCY_SERVICES,
        )


class FirstAidDetailView(MethodView):
    """Display step-by-step first-aid instructions, warnings, and emergency help for a category."""

    decorators = [login_required]

    def get(self, slug: str):
        lang = _active_lang()
        guide = FirstAidGuide.get_by_slug(slug, lang=lang)
        if not guide:
            abort(404)

        total_steps = len(guide["steps"])
        raw_step = request.args.get("step", "1").strip()
        try:
            current_step = int(raw_step)
        except ValueError:
            current_step = 1
        current_step = max(1, min(current_step, max(total_steps, 1)))

        related_guides = []
        related_type = guide.get("related_disaster_type")
        if related_type:
            try:
                related_guides = PreparednessGuide.list_resources(
                    disaster_type=related_type
                )[:3]
            except Exception:
                current_app.logger.debug(
                    "Related preparedness guides unavailable for first-aid view"
                )

        all_categories = FirstAidGuide.list_categories(lang=lang)
        return render_template(
            "first_aid_detail.html",
            active_nav="first_aid",
            guide=guide,
            current_step=current_step,
            total_steps=total_steps,
            active_step_obj=guide["steps"][current_step - 1] if total_steps else None,
            all_categories=all_categories,
            related_guides=related_guides,
            services=SafetyData.EMERGENCY_SERVICES,
        )
