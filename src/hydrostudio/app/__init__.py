"""HydroStudio bundled interactive web application (FastAPI + static SPA)."""
from .server import create_app, launch_app

__all__ = ["create_app", "launch_app"]
