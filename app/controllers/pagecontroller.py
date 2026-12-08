from flask import render_template


class PageController:
    def placeholder(self, name, label):
        return render_template(
            "placeholder.html", active_nav=name, page_label=label
        )
