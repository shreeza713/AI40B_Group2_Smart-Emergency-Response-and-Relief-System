
from flask import render_template, request, redirect, url_for, session


class AccessibilityController:

    @staticmethod
    def index():
        return render_template(
            "accessibility.html",
            large_text=session.get("large_text", False),
            high_contrast=session.get("high_contrast", False)
        )

    @staticmethod
    def save_settings():
        session["large_text"] = request.form.get("large_text") == "on"
        session["high_contrast"] = request.form.get("high_contrast") == "on"

        return redirect(url_for("accessibility.index"))
