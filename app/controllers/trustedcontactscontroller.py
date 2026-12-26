"""JSON API controllers for trusted emergency contacts."""

from flask import jsonify, request, session
from flask.views import MethodView

from app.models.role import RoleModel
from app.models.trustedcontactmodel import TrustedContactModel
from app.models.user import User
from app.utils.auth_guards import api_user_required


def _require_trusted_contacts_feature():
    """Return a JSON error response when the current user cannot use trusted contacts."""
    user = User.find_by_id(session.get("user_id"))
    if not user:
        return jsonify({"error": "Authentication required."}), 401

    account_role = (user.get("role") or "user").lower()
    role_keys = RoleModel.get_user_roles(user.get("id"), account_role)
    if not RoleModel.can_access(account_role, role_keys, "trusted_contacts"):
        return jsonify({"error": "Trusted contacts are not enabled for your role."}), 403
    return None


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
        error = _require_trusted_contacts_feature()
        if error:
            return error
        contacts = TrustedContactModel.list_for_user(session["user_id"])
        return jsonify({"contacts": contacts})

    def post(self):
        error = _require_trusted_contacts_feature()
        if error:
            return error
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
        error = _require_trusted_contacts_feature()
        if error:
            return error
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
        error = _require_trusted_contacts_feature()
        if error:
            return error
        deleted = TrustedContactModel.delete(contact_id, session["user_id"])
        if not deleted:
            return jsonify({"error": "Trusted contact not found."}), 404

        return jsonify({"deleted": True})
