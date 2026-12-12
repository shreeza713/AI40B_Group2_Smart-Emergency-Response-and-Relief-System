from flask import flash, redirect, render_template, request, session, url_for

from app.controllers.basecontroller import BaseController
from app.models.usermodel import User


class UserController(BaseController):
    def register(self):
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")

            if not name or not email or not password:
                flash("Name, email and password are all required.", "error")
            elif "@" not in email:
                flash("Enter a valid email address.", "error")
            elif len(password) < 6:
                flash("Password must be at least 6 characters.", "error")
            elif password != confirm:
                flash("The two passwords do not match.", "error")
            elif User.find_by_email(email):
                flash("An account with that email already exists.", "error")
            else:
                user = User(name, email, password)
                user.save()
                session["user_id"] = user.id
                session["user_name"] = user.name
                session["user_role"] = user.role
                flash("Account created. You are signed in.", "success")
                return redirect(url_for("report.index"))

        return render_template("user_register.html", active_nav="")

    def login(self):
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.authenticate(email, password)

            if not user:
                flash("Invalid email or password.", "error")
            else:
                session.clear()
                session["user_id"] = user.id
                session["user_name"] = user.name
                session["user_role"] = user.role
                flash("Welcome back, " + user.name + ".", "success")
                next_url = request.args.get("next", "")
                if (
                    user.is_admin
                    and next_url.startswith("/")
                    and not next_url.startswith("//")
                ):
                    return redirect(next_url)
                if user.is_admin:
                    return redirect(url_for("admin.index"))
                return redirect(url_for("report.index"))

        return render_template("user_login.html", active_nav="")

    def logout(self):
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("report.index"))
