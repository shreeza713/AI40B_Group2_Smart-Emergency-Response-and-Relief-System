
from flask import session, redirect, url_for, flash


class AccessibilityController:

    @staticmethod
    def index():
        settings = {
            "large_text": session.get("large_text", False),
            "high_contrast": session.get("high_contrast", False),
            "voice_guidance": session.get("voice_guidance", False)
        }

        return settings

    @staticmethod
    def save_settings():
        from flask import request

        session["large_text"] = request.form.get("large_text") == "on"
        session["high_contrast"] = request.form.get("high_contrast") == "on"
        session["voice_guidance"] = request.form.get("voice_guidance") == "on"

        flash("Accessibility settings saved successfully!", "success")

        return redirect(url_for("accessibility.index"))
