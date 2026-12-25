from flask import Blueprint

from app.controllers.metricscontrollers import MetricsController

metrics_bp = Blueprint("metrics", __name__, url_prefix="/metrics")
controller = MetricsController()

metrics_bp.add_url_rule("/", "index", controller.index)
metrics_bp.add_url_rule("/data", "data", controller.data)
metrics_bp.add_url_rule("/export/<fmt>", "export", controller.export)