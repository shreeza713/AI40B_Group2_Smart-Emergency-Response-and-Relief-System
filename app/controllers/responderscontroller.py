
import math

from flask import render_template, request, redirect, url_for, flash

from app.models.respondermodel import ResponderModel
from app.models.assignmentmodel import AssignmentModel


class RespondersController:

    # Emergency type to volunteer skill mapping used by the AI matcher.
    REPORT_TYPE_SKILLS = {
        "Fire": ["fire_safety"],
        "Medical Emergency": ["medical", "first_aid"],
        "Road Accident": ["first_aid", "medical"],
        "Flood": ["search_rescue", "first_aid"],
        "Landslide": ["search_rescue", "first_aid"],
        "Earthquake": ["search_rescue", "first_aid"],
        "Building Collapse": ["search_rescue", "first_aid"],
        "Rescue Required": ["search_rescue", "first_aid"],
        "Other": [],
    }

    @staticmethod
    def calculate_distance(lat1, lon1, lat2, lon2):

        radius = 6371

        lat1 = math.radians(lat1)
        lon1 = math.radians(lon1)
        lat2 = math.radians(lat2)
        lon2 = math.radians(lon2)

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1) * math.cos(lat2)
            * math.sin(dlon / 2) ** 2
        )

        return radius * 2 * math.asin(math.sqrt(a))

    @staticmethod
    def get_recommendations():

        # Temporary incident for demonstration
        incident = {
            "id": 1,
            "type": "Medical Emergency",
            "location": "Kathmandu",
            "lat": 27.7172,
            "lon": 85.3240,
            "skills": ["medical"],
            "equipment": []
        }

        recommendations = []

        for responder in ResponderModel.get_available():

            if not set(incident["skills"]).issubset(set(responder["skill_codes"])):
                continue

            distance = None
            if responder["lat"] is not None and responder["lon"] is not None:
                distance = RespondersController.calculate_distance(
                    incident["lat"],
                    incident["lon"],
                    responder["lat"],
                    responder["lon"]
                )

            workload = AssignmentModel.get_active_workload(
                responder["id"]
            )

            recommendations.append({
                **responder,
                "distance": round(distance, 2) if distance is not None else None,
                "workload": workload
            })

        recommendations.sort(
            key=lambda r: (
                r["distance"] is None,
                r["distance"] if r["distance"] is not None else math.inf,
                r["workload"],
            )
        )

        return incident, recommendations

    @staticmethod
    def build_incident_from_report(report):
        """Build the dispatch incident from a real victim emergency report."""
        emergency_type = (report.get("emergency_type") or "Other").strip()
        latitude = report.get("latitude")
        longitude = report.get("longitude")
        return {
            "id": report.get("id"),
            "reference_id": report.get("reference_id") or "",
            "type": emergency_type,
            "location": report.get("location") or "",
            "lat": float(latitude) if latitude is not None else None,
            "lon": float(longitude) if longitude is not None else None,
            "skills": RespondersController.REPORT_TYPE_SKILLS.get(
                emergency_type, []
            ),
            "equipment": [],
            "description": report.get("description") or "",
            "severity": report.get("severity") or "",
            "status": report.get("status") or "",
        }

    @staticmethod
    def get_recommendations_for_report(report):
        """Let AI rank available responders near the victim area."""
        incident = RespondersController.build_incident_from_report(report)
        required_skills = incident["skills"]
        recommendations = []

        for responder in ResponderModel.get_available():
            codes = set(responder.get("skill_codes") or [])
            matched = [skill for skill in required_skills if skill in codes]
            if required_skills and not matched:
                continue

            distance = None
            if (
                incident["lat"] is not None
                and incident["lon"] is not None
                and responder.get("lat") is not None
                and responder.get("lon") is not None
            ):
                distance = RespondersController.calculate_distance(
                    incident["lat"],
                    incident["lon"],
                    responder["lat"],
                    responder["lon"],
                )

            workload = AssignmentModel.get_active_workload(responder["id"])
            score = len(matched) * 20
            if distance is not None:
                score += max(0, 60 - distance * 5)
            score -= workload * 5

            reason_parts = []
            if matched:
                reason_parts.append("skill match")
            if distance is not None:
                reason_parts.append(f"{round(distance, 2)} km away")
            reason_parts.append("available")

            recommendations.append(
                {
                    **responder,
                    "distance": round(distance, 2) if distance is not None else None,
                    "workload": workload,
                    "matched_skills": matched,
                    "match_score": score,
                    "match_reason": ", ".join(reason_parts),
                }
            )

        recommendations.sort(
            key=lambda r: (
                r["distance"] is None,
                r["distance"] if r["distance"] is not None else math.inf,
                -len(r.get("matched_skills") or []),
                r["workload"],
            )
        )
        return incident, recommendations

    @staticmethod
    def index():

        incident, recommendations = (
            RespondersController.get_recommendations()
        )

        return render_template(
            "responders.html",
            incident=incident,
            recommendations=recommendations,
            assignments=AssignmentModel.get_all()
        )

    @staticmethod
    def assign(responder_id=None):

        if responder_id is None:
            try:
                responder_id = request.form.get(
                    "responder_id", type=int
                )
            except RuntimeError:
                responder_id = None

        responder = ResponderModel.get_by_id(responder_id)

        if responder and responder_id is None:
            responder_id = responder.get("id")

        incident, recommendations = (
            RespondersController.get_recommendations()
        )

        if not responder or not any(
            r["id"] == responder_id for r in recommendations
        ):
            flash("Responder is unavailable or unsuitable.", "error")
            return redirect(url_for("responders.index"))

        if any(
            a["responder_id"] == responder_id
            and a["incident_id"] == incident["id"]
            and a["status"] in ["Pending", "Accepted", "En Route"]
            for a in AssignmentModel.get_all()
        ):
            flash("Responder already assigned to this incident.", "error")
            return redirect(url_for("responders.index"))

        AssignmentModel.create(incident["id"], responder)

        flash("Responder assigned successfully!", "success")

        return redirect(url_for("responders.index"))

    @staticmethod
    def respond(assignment_id, decision=None):

        if decision is None:
            try:
                decision = request.form.get("decision")
            except RuntimeError:
                decision = None

        if decision == "accept":
            status = "Accepted"
        elif decision == "decline":
            status = "Declined"
        else:
            flash("Invalid decision.", "error")
            return redirect(url_for("responders.index"))

        success = AssignmentModel.update(
            assignment_id, status
        )

        if success:
            flash("Assignment " + status.lower() + "!", "success")
        else:
            flash("Unable to update assignment.", "error")

        return redirect(url_for("responders.index"))

