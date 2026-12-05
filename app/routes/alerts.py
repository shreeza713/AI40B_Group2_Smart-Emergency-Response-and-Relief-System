from flask import Blueprint, render_template, request
from app.utils.heatmap import build_alerts_view

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/alerts")
def index():
    disaster_type = request.args.get("type", "all")
    frame = request.args.get("frame", "5")
    near_zone_id = request.args.get("near", "thamel")

    context = build_alerts_view(
        disaster_type=disaster_type,
        frame=frame,
        near_zone_id=near_zone_id,
    )
    context["active_nav"] = "alerts"
    context["active_page"] = "alerts"
    return render_template("heatmap.html", **context)