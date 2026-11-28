"""Extensiones de Flask creadas una sola vez y enlazadas a la app en la factory."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
