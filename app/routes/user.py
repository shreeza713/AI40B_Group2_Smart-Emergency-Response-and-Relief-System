from flask import Blueprint

from app.controllers.usercontroller import UserController


class UserRoutes:
    def __init__(self):
        self.bp = Blueprint("user", __name__, url_prefix="/user")
        self.controller = UserController()

    def register(self):
        self.bp.route(
            "/register", endpoint="register", methods=["GET", "POST"]
        )(self.controller.register)
        self.bp.route(
            "/login", endpoint="login", methods=["GET", "POST"]
        )(self.controller.login)
        self.bp.route("/logout", endpoint="logout")(self.controller.logout)
        return self.bp
