"""Pruebas de la página "Acerca del proyecto"."""

import re

from app.acerca import PASOS, REQUISITOS, enlaces


def _html(respuesta):
    return respuesta.get_data(as_text=True)


def test_pagina_acerca_carga_y_esta_en_el_menu(client):
    respuesta = client.get("/acerca")
    assert respuesta.status_code == 200
    html = _html(respuesta)
    assert "Acerca del proyecto" in html
    assert re.search(r'href="/acerca"\s+aria-current=page', html)
    assert 'href="/acerca"' in _html(client.get("/"))


def test_diagrama_tiene_el_flujo_completo_en_orden(client):
    html = _html(client.get("/acerca"))
    orden = ["Repositorio", "Integración continua", "Seguridad", "Entrega", "Despliegue"]
    posiciones = [html.index(f"<strong>{titulo}</strong>") for titulo in orden]
    assert posiciones == sorted(posiciones)
    for herramienta in ("GitHub Actions", "Gitleaks", "Trivy", "CodeQL", "GHCR", "Loki", "Grafana"):
        assert herramienta in html


def test_requisitos_de_la_docente(client):
    html = _html(client.get("/acerca"))
    for requisito, _ in REQUISITOS:
        assert requisito in html
    assert len(PASOS) == 6


def test_enlaces_al_repositorio_configurables(app, client):
    app.config["REPO_URL"] = "https://github.com/ejemplo/repo"
    html = _html(client.get("/acerca"))
    assert 'href="https://github.com/ejemplo/repo/actions"' in html
    assert "pkgs/container/gestor-tareas-devops" in html


def test_enlaces_internos_no_abren_pestana_nueva():
    lista = enlaces("https://repo", "http://g", "http://p")
    internos = [url for _, url, externo in lista if not externo]
    assert internos == ["/health", "/metrics", "/api/tasks"]
