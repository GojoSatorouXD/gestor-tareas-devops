"""Genera tráfico realista contra el Gestor de Tareas para mover las gráficas de Grafana.

Solo usa la biblioteca estándar de Python (no requiere instalar nada).

Ejemplos:
    python scripts/generar_trafico.py                         # 2 minutos de tráfico normal
    python scripts/generar_trafico.py --duracion 300 --rps 8  # 5 minutos, ~8 peticiones/s
    python scripts/generar_trafico.py --errores 30            # 30 % de peticiones a /demo/error
    python scripts/generar_trafico.py --lentas 10             # 10 % de peticiones a /demo/lento

--errores y --lentas necesitan DEMO_MODE=true en la app.
"""

import argparse
import json
import random
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, timedelta

TITULOS = [
    "Preparar sustentación",
    "Revisar pipeline de CI",
    "Actualizar dependencias",
    "Escribir pruebas de regresión",
    "Configurar alertas",
    "Revisar dashboard de Grafana",
    "Documentar arquitectura",
    "Comprar mercado",
    "Pagar servicios",
    "Estudiar para el parcial",
    "Leer sobre Kubernetes",
    "Reunión de equipo",
]
CATEGORIAS = ["universidad", "trabajo", "casa", "personal", "devops"]
PRIORIDADES = ["baja", "media", "alta"]
ESTADOS = ["pendiente", "en_progreso", "completada"]


class Cliente:
    def __init__(self, base_url, timeout=15):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.codigos = Counter()

    def pedir(self, metodo, ruta, cuerpo=None):
        datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
        peticion = urllib.request.Request(
            self.base_url + ruta,
            data=datos,
            method=metodo,
            headers={"Content-Type": "application/json"} if datos else {},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=self.timeout) as respuesta:
                codigo = respuesta.status
                contenido = respuesta.read()
        except urllib.error.HTTPError as error:
            codigo, contenido = error.code, b""
        except (urllib.error.URLError, TimeoutError) as error:
            self.codigos["sin_conexion"] += 1
            print(f"  ! {metodo} {ruta}: {error}")
            return None, None
        self.codigos[codigo] += 1
        try:
            return codigo, json.loads(contenido) if contenido else None
        except ValueError:
            return codigo, None


def tarea_aleatoria():
    # Algunas fechas en el pasado para que existan tareas vencidas.
    dias = random.randint(-10, 20)
    return {
        "titulo": random.choice(TITULOS),
        "descripcion": "Generada por el script de tráfico",
        "prioridad": random.choice(PRIORIDADES),
        "categoria": random.choice(CATEGORIAS),
        "fecha_limite": (date.today() + timedelta(days=dias)).isoformat()
        if random.random() < 0.8
        else None,
    }


def accion_normal(cliente, ids):
    """Elige una acción con pesos parecidos al uso real (más lecturas que escrituras)."""
    accion = random.choices(
        ["listar", "filtrar", "ver", "crear", "actualizar", "completar", "eliminar", "web", "404"],
        weights=[20, 12, 12, 15, 8, 8, 4, 15, 6],
    )[0]

    if accion == "listar":
        cliente.pedir("GET", "/api/tasks")
    elif accion == "filtrar":
        filtro = random.choice(
            ["estado=pendiente", "prioridad=alta", "vencidas=true", "q=revisar", "categoria=devops"]
        )
        cliente.pedir("GET", f"/api/tasks?{filtro}")
    elif accion == "crear" or not ids:
        codigo, datos = cliente.pedir("POST", "/api/tasks", tarea_aleatoria())
        if codigo == 201 and datos:
            ids.append(datos["id"])
    elif accion == "ver":
        cliente.pedir("GET", f"/api/tasks/{random.choice(ids)}")
    elif accion == "actualizar":
        cliente.pedir(
            "PATCH", f"/api/tasks/{random.choice(ids)}", {"estado": random.choice(ESTADOS)}
        )
    elif accion == "completar":
        cliente.pedir("PATCH", f"/api/tasks/{random.choice(ids)}", {"estado": "completada"})
    elif accion == "eliminar" and len(ids) > 5:
        tarea_id = ids.pop(random.randrange(len(ids)))
        cliente.pedir("DELETE", f"/api/tasks/{tarea_id}")
    elif accion == "web":
        cliente.pedir("GET", random.choice(["/", "/estadisticas", "/?vencidas=1", "/tareas/nueva"]))
    elif accion == "404":
        # Errores del cliente (4xx): recursos que no existen o datos inválidos.
        if random.random() < 0.5:
            cliente.pedir("GET", "/api/tasks/999999")
        else:
            cliente.pedir("POST", "/api/tasks", {"titulo": "", "prioridad": "urgente"})


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--url", default="http://localhost:8000", help="URL base de la app")
    parser.add_argument(
        "--duracion", type=int, default=120, help="segundos de tráfico (defecto 120)"
    )
    parser.add_argument(
        "--rps", type=float, default=5, help="peticiones por segundo aprox. (defecto 5)"
    )
    parser.add_argument("--errores", type=float, default=0, help="%% de peticiones a /demo/error")
    parser.add_argument("--lentas", type=float, default=0, help="%% de peticiones a /demo/lento")
    args = parser.parse_args()

    cliente = Cliente(args.url)
    codigo, _ = cliente.pedir("GET", "/health")
    if codigo != 200:
        raise SystemExit(f"La app no responde en {args.url}/health (código {codigo}).")

    _, existentes = cliente.pedir("GET", "/api/tasks")
    ids = [t["id"] for t in existentes or []]

    print(
        f"Generando tráfico contra {args.url} durante {args.duracion}s "
        f"(~{args.rps} req/s, errores {args.errores}%, lentas {args.lentas}%). Ctrl+C para detener."
    )
    fin = time.monotonic() + args.duracion
    siguiente_reporte = time.monotonic() + 10
    try:
        while time.monotonic() < fin:
            azar = random.uniform(0, 100)
            if azar < args.errores:
                cliente.pedir("GET", "/demo/error")
            elif azar < args.errores + args.lentas:
                cliente.pedir("GET", f"/demo/lento?segundos={random.choice([1.5, 2, 3])}")
            else:
                accion_normal(cliente, ids)

            if time.monotonic() >= siguiente_reporte:
                print(f"  ... {sum(cliente.codigos.values())} peticiones {dict(cliente.codigos)}")
                siguiente_reporte += 10
            time.sleep(random.expovariate(args.rps))
    except KeyboardInterrupt:
        print("\nDetenido por el usuario.")

    print(f"Total: {sum(cliente.codigos.values())} peticiones. Códigos: {dict(cliente.codigos)}")


if __name__ == "__main__":
    main()
