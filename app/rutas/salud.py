"""Endpoint de salud: lo usan Docker (healthcheck) y el monitoreo."""

import logging

from flask import Blueprint, jsonify
from sqlalchemy import text

from ..extensions import db

bp = Blueprint("salud", __name__)
log = logging.getLogger("gestor")


@bp.get("/health")
def health():
    """Responde 200 si la app y la base de datos funcionan; 503 si la BD no responde."""
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok", database="ok"), 200
    except Exception:  # noqa: BLE001 - cualquier fallo de BD significa "no saludable"
        log.exception("Health check: la base de datos no responde")
        return jsonify(status="error", database="no disponible"), 503
