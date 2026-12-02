"""Pruebas de la exportación de tareas a CSV y Excel."""

import csv
import io
from datetime import date

import pytest
from openpyxl import load_workbook

from app.exportar import describir_filtros, neutralizar_formula
from app.extensions import db
from app.models import Subtarea


def _filas_csv(respuesta):
    texto = respuesta.get_data().decode("utf-8-sig")
    return list(csv.reader(io.StringIO(texto)))


def test_exportar_csv_con_todas_las_tareas(client, tareas_variadas):
    respuesta = client.get("/tareas/exportar.csv")
    assert respuesta.status_code == 200
    assert respuesta.mimetype == "text/csv"
    assert "attachment" in respuesta.headers["Content-Disposition"]
    assert respuesta.headers["Content-Disposition"].endswith('.csv"')
    # BOM UTF-8: Excel lo necesita para mostrar bien las tildes.
    assert respuesta.get_data().startswith(b"\xef\xbb\xbf")
    filas = _filas_csv(respuesta)
    assert filas[0][:3] == ["ID", "Título", "Descripción"]
    assert len(filas) == 1 + 4


def test_exportar_csv_respeta_filtros_y_orden(client, tareas_variadas):
    filas = _filas_csv(client.get("/tareas/exportar.csv?prioridad=alta&orden=titulo&dir=desc"))
    assert [f[1] for f in filas[1:]] == ["Llamar al banco", "Informe mensual"]


def test_exportar_csv_marca_vencidas_y_fechas(client, tareas_variadas, hoy):
    filas = {f[1]: f for f in _filas_csv(client.get("/tareas/exportar.csv"))[1:]}
    assert filas["Informe mensual"][7] == "Sí"
    assert filas["Llamar al banco"][7] == "No"
    assert filas["Llamar al banco"][5] == ""
    assert date.fromisoformat(filas["Estudiar DevOps"][5]) > hoy


def test_exportar_incluye_progreso_del_checklist(client, crear_tarea):
    tarea = crear_tarea(titulo="Con checklist")
    tarea.subtareas.extend([Subtarea(texto="a", hecha=True), Subtarea(texto="b")])
    db.session.commit()
    filas = _filas_csv(client.get("/tareas/exportar.csv"))
    assert filas[1][8] == "1/2"


def test_exportar_excel(client, tareas_variadas):
    respuesta = client.get("/tareas/exportar.xlsx?estado=pendiente")
    assert respuesta.status_code == 200
    assert respuesta.mimetype.endswith("spreadsheetml.sheet")
    libro = load_workbook(io.BytesIO(respuesta.get_data()))
    assert libro.sheetnames == ["Tareas", "Resumen"]
    hoja = libro["Tareas"]
    assert hoja["B1"].value == "Título"
    assert hoja.max_row == 1 + 2
    assert hoja.freeze_panes == "A2"
    assert hoja.auto_filter.ref
    assert libro["Resumen"]["B3"].value == 2
    assert "estado=pendiente" in libro["Resumen"]["B4"].value


def test_exportar_excel_guarda_fechas_como_fecha(client, crear_tarea):
    crear_tarea(titulo="Con fecha", fecha_limite=date(2026, 12, 3))
    libro = load_workbook(io.BytesIO(client.get("/tareas/exportar.xlsx").get_data()))
    assert libro["Tareas"]["F2"].value.date() == date(2026, 12, 3)


@pytest.mark.regresion
def test_exportar_no_ejecuta_formulas(client, crear_tarea):
    """Seguridad (CSV injection): un título como =HYPERLINK(...) no debe ser fórmula."""
    crear_tarea(titulo='=HYPERLINK("http://malo.example","clic")', categoria="+cmd")
    filas = _filas_csv(client.get("/tareas/exportar.csv"))
    assert filas[1][1].startswith("'=")
    assert filas[1][6] == "'+cmd"
    hoja = load_workbook(io.BytesIO(client.get("/tareas/exportar.xlsx").get_data()))["Tareas"]
    assert hoja["B2"].data_type == "s"
    assert hoja["B2"].value.startswith("'=")


def test_formato_desconocido_responde_404(client):
    assert client.get("/tareas/exportar.pdf").status_code == 404


def test_exportar_lista_vacia(client):
    assert len(_filas_csv(client.get("/tareas/exportar.csv"))) == 1


def test_neutralizar_formula():
    assert neutralizar_formula("-5") == "'-5"
    assert neutralizar_formula("@SUMA") == "'@SUMA"
    assert neutralizar_formula("Normal") == "Normal"
    assert neutralizar_formula(7) == 7


def test_describir_filtros():
    filtros = {"estado": "pendiente", "texto": "informe", "solo_vencidas": True, "categoria": None}
    assert describir_filtros(filtros, "titulo", "desc") == (
        'estado=pendiente, búsqueda="informe", solo vencidas, orden=titulo desc'
    )
    assert describir_filtros({}) == ""
