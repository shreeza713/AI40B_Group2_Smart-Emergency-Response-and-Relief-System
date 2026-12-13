from flask import Flask, redirect, url_for
from routes.navigation import map_bp

app = Flask(__name__)
app.register_blueprint(map_bp)


@app.route("/")
def index():
    return redirect(url_for("map_bp.live_map"))


if __name__ == "__main__":
    app.run(debug=True)