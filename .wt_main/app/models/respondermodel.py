
class ResponderModel:

    # Sample responder information stored in Python
    responders = [
        {
            "id": 1,
            "name": "Ram Sharma",
            "location": "Kathmandu",
            "lat": 27.7172,
            "lon": 85.3240,
            "skills": ["medical", "first aid"],
            "equipment": ["ambulance", "first aid kit"],
            "available": True
        },
        {
            "id": 2,
            "name": "Sita Thapa",
            "location": "Lalitpur",
            "lat": 27.6644,
            "lon": 85.3188,
            "skills": ["fire", "rescue"],
            "equipment": ["fire extinguisher", "rescue kit"],
            "available": True
        },
        {
            "id": 3,
            "name": "Hari Gurung",
            "location": "Bhaktapur",
            "lat": 27.6710,
            "lon": 85.4298,
            "skills": ["medical", "rescue"],
            "equipment": ["ambulance", "rescue kit"],
            "available": True
        },
        {
            "id": 4,
            "name": "Mina Rai",
            "location": "Kathmandu",
            "lat": 27.7100,
            "lon": 85.3100,
            "skills": ["fire", "medical"],
            "equipment": ["fire extinguisher", "first aid kit"],
            "available": True
        }
    ]

    @classmethod
    def get_all(cls):
        return cls.responders

    @classmethod
    def get_by_id(cls, responder_id):
        for responder in cls.responders:
            if responder["id"] == responder_id:
                return responder
        return None

    @classmethod
    def get_available(cls):
        return [
            responder for responder in cls.responders
            if responder["available"]
        ]

    @classmethod
    def update(cls, responder_id, updates):
        responder = cls.get_by_id(responder_id)

        if responder:
            responder.update(updates)
            return True

        return False
