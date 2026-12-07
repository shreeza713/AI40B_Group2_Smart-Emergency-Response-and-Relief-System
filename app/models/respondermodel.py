
import json
import os

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATA_FILE = os.path.join(BASE_DIR, "responders.json")


class ResponderModel:

    @staticmethod
    def get_all():
        if not os.path.exists(DATA_FILE):
            return []

        with open(DATA_FILE, "r") as file:
            return json.load(file)

    @staticmethod
    def get_by_id(responder_id):
        responders = ResponderModel.get_all()

        for responder in responders:
            if str(responder["id"]) == str(responder_id):
                return responder

        return None

    @staticmethod
    def update(responder_id, updates):
        responders = ResponderModel.get_all()

        for responder in responders:
            if str(responder["id"]) == str(responder_id):
                responder.update(updates)

                with open(DATA_FILE, "w") as file:
                    json.dump(responders, file, indent=4)

                return True

        return False

