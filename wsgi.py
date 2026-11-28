"""Punto de entrada WSGI (lo usan Gunicorn y ``flask run``)."""

from app import create_app

app = create_app()
