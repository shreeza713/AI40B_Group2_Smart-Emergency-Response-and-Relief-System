
from datetime import datetime


class AssignmentModel:

    assignments = []

    @classmethod
    def get_all(cls):
        return cls.assignments

    @classmethod
    def create(cls, incident_id, responder):

        assignment = {
            "id": len(cls.assignments) + 1,
            "incident_id": incident_id,
            "responder_id": responder["id"],
            "responder_name": responder["name"],
            "status": "Pending",
            "created_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M"
            )
        }

        cls.assignments.append(assignment)

        return assignment

    @classmethod
    def update(cls, assignment_id, status):

        for assignment in cls.assignments:

            if assignment["id"] == assignment_id:

                if assignment["status"] != "Pending":
                    return False

                if status not in ["Accepted", "Declined"]:
                    return False

                assignment["status"] = status
                return True

        return False

    @classmethod
    def get_active_workload(cls, responder_id):

        return sum(
            1 for assignment in cls.assignments
            if assignment["responder_id"] == responder_id
            and assignment["status"] in [
                "Pending", "Accepted", "En Route"
            ]
        )

