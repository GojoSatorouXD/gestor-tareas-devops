"""Pruebas de la configuración de observabilidad (Grafana, Loki, Alloy y Compose).

No levantan contenedores: revisan los archivos de configuración para que un
cambio no rompa el dashboard provisionado ni la recolección de logs.
"""

import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
MONITOREO = RAIZ / "monitoreo"
DASHBOARD = MONITOREO / "grafana" / "dashboards" / "gestor-tareas.json"

pytestmark = pytest.mark.regresion


@pytest.fixture(scope="module")
def dashboard():
    return json.loads(DASHBOARD.read_text(encoding="utf-8"))


def _leer(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


def test_dashboard_ids_unicos_y_sin_paneles_superpuestos(dashboard):
    paneles = dashboard["panels"]
    ids = [p["id"] for p in paneles]
    assert len(ids) == len(set(ids))
    ocupadas = set()
    for panel in paneles:
        g = panel["gridPos"]
        celdas = {
            (x, y) for x in range(g["x"], g["x"] + g["w"]) for y in range(g["y"], g["y"] + g["h"])
        }
        assert not celdas & ocupadas, f"el panel {panel['title']!r} se superpone con otro"
        assert g["x"] + g["w"] <= 24
        ocupadas |= celdas


def test_dashboard_conserva_los_paneles_de_metricas(dashboard):
    titulos = {p["title"] for p in dashboard["panels"]}
    for titulo in ("Peticiones por segundo", "Tasa de errores 5xx", "Latencia p95", "Vencidas"):
        assert titulo in titulos


def test_dashboard_tiene_panel_de_logs_de_loki(dashboard):
    paneles_logs = [p for p in dashboard["panels"] if p["type"] == "logs"]
    assert paneles_logs, "debe existir al menos un panel de logs"
    for panel in paneles_logs:
        assert panel["datasource"]["uid"] == "loki"
        assert '{servicio="app"' in panel["targets"][0]["expr"]


def test_datasources_provisionados_con_los_uid_del_dashboard(dashboard):
    usados = {
        p["datasource"]["uid"] for p in dashboard["panels"] if p.get("datasource") is not None
    }
    carpeta = MONITOREO / "grafana" / "provisioning" / "datasources"
    definidos = "".join(f.read_text(encoding="utf-8") for f in carpeta.glob("*.yml"))
    for uid in usados:
        assert f"uid: {uid}" in definidos
    assert "url: http://loki:3100" in definidos


def test_alloy_envia_los_logs_a_loki_y_extrae_el_nivel():
    config = _leer("monitoreo/alloy/config.alloy")
    assert 'url = "http://loki:3100/loki/api/v1/push"' in config
    assert "com.docker.compose.project=gestor-tareas" in config
    assert "(?P<nivel>" in config


def test_compose_levanta_loki_y_alloy():
    compose = _leer("docker-compose.yml")
    for servicio in ("loki:", "alloy:", "prometheus:", "grafana:", "app:", "db:"):
        assert f"\n  {servicio}" in compose
    assert "/var/run/docker.sock:/var/run/docker.sock:ro" in compose
    assert "retention_period: 168h" in _leer("monitoreo/loki/config.yml")
