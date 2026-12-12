from flask import render_template

from app.controllers.basecontroller import BaseController


class PageController(BaseController):
    def placeholder(self, name, label):
        return render_template(
            "placeholder.html", active_nav=name, page_label=label
        )
