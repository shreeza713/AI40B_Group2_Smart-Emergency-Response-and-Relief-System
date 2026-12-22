from app.models.volunteerprofilemodel import VolunteerProfileModel

class ResponderModel:

    @classmethod
    def get_all(cls):
        return VolunteerProfileModel.list_for_dispatch()

    @classmethod
    def get_by_id(cls, responder_id):
        for responder in cls.get_all():
            if responder["id"] == responder_id:
                return responder
        return None

    @classmethod
    def get_available(cls):
        return [
            responder for responder in cls.get_all()
            if responder["available"]
        ]
