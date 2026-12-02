"""Blueprint package for ResponZa routes."""

from app.routes.main import main_bp
from app.routes.security import security_bp

__all__ = ["main_bp", "security_bp"]
