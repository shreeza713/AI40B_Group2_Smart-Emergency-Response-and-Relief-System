"""JSON API controllers for trusted emergency contacts."""

from flask import jsonify, request, session
from flask.views import MethodView

from app.models.trustedcontactmodel import TrustedContactModel
from app.utils.auth_guards import api_user_required


def _read_json_payload():
    if not request.is_json:
        return None, (jsonify({"error": "Content-Type must be application/json."}), 415)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, (jsonify({"error": "A JSON object is required."}), 400)

    return payload, None


class TrustedContactsCollectionView(MethodView):
    """List and create trusted emergency contacts for the current user."""

    decorators = [api_user_required]

    def get(self):
        contacts = TrustedContactModel.list_for_user(session["user_id"])
        return jsonify({"contacts": contacts})

    def post(self):
        payload, error = _read_json_payload()
        if error:
            return error

        try:
            contact_id = TrustedContactModel.create(
                session["user_id"],
                payload.get("name"),
                payload.get("phone"),
                payload.get("relationship"),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        return jsonify(
            {
                "contact": {
                    "id": contact_id,
                    "name": payload["name"].strip(),
                    "phone": payload["phone"].strip(),
                    "relationship": payload["relationship"].strip(),
                }
            }
        ), 201


class TrustedContactItemView(MethodView):
    """Update or delete a trusted contact owned by the current user."""

    decorators = [api_user_required]

    def put(self, contact_id):
        payload, error = _read_json_payload()
        if error:
            return error

        try:
            updated = TrustedContactModel.update(
                contact_id,
                session["user_id"],
                payload.get("name"),
                payload.get("phone"),
                payload.get("relationship"),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        if not updated:
            return jsonify({"error": "Trusted contact not found."}), 404

        return jsonify(
            {
                "contact": {
                    "id": contact_id,
                    "name": payload["name"].strip(),
                    "phone": payload["phone"].strip(),
                    "relationship": payload["relationship"].strip(),
                }
            }
        )

    def delete(self, contact_id):
        deleted = TrustedContactModel.delete(contact_id, session["user_id"])
        if not deleted:
            return jsonify({"error": "Trusted contact not found."}), 404

        return jsonify({"deleted": True})
