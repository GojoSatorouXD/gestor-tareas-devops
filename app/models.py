"""Modelo de datos: tareas, subtareas (checklist) e historial de cambios.

Relaciones (una tarea tiene muchas subtareas y muchos cambios):

    tasks 1 ──< subtareas        tasks 1 ──< cambios

Al eliminar una tarea se eliminan también sus subtareas y su historial
(``cascade="all, delete-orphan"``).
"""

from datetime import UTC, date, datetime

from .extensions import db

PRIORIDADES = ("baja", "media", "alta")
ESTADOS = ("pendiente", "en_progreso", "completada")

# Textos legibles para mostrar en las vistas web.
ETIQUETAS_ESTADO = {
    "pendiente": "Pendiente",
    "en_progreso": "En progreso",
    "completada": "Completada",
}


def _ahora():
    return datetime.now(UTC)


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text, nullable=False, default="")
    prioridad = db.Column(db.String(10), nullable=False, default="media")
    estado = db.Column(db.String(20), nullable=False, default="pendiente")
    fecha_limite = db.Column(db.Date, nullable=True)
    categoria = db.Column(db.String(50), nullable=True)
    creada_en = db.Column(db.DateTime(timezone=True), nullable=False, default=_ahora)
    actualizada_en = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_ahora, onupdate=_ahora
    )

    # selectin: al listar tareas, las subtareas de todas se cargan en UNA consulta extra
    # (y no una consulta por tarea, el problema "N+1").
    subtareas = db.relationship(
        "Subtarea",
        back_populates="tarea",
        cascade="all, delete-orphan",
        order_by="Subtarea.id",
        lazy="selectin",
    )
    cambios = db.relationship(
        "Cambio",
        back_populates="tarea",
        cascade="all, delete-orphan",
        order_by="(Cambio.fecha.desc(), Cambio.id.desc())",
    )

    @property
    def progreso(self):
        """Avance del checklist: {'total': 4, 'hechas': 1, 'porcentaje': 25}."""
        total = len(self.subtareas)
        hechas = sum(1 for s in self.subtareas if s.hecha)
        return {
            "total": total,
            "hechas": hechas,
            "porcentaje": round(hechas * 100 / total) if total else 0,
        }

    def esta_vencida(self, hoy=None):
        """Una tarea está vencida si su fecha límite ya pasó y no está completada."""
        hoy = hoy or date.today()
        return (
            self.fecha_limite is not None
            and self.estado != "completada"
            and self.fecha_limite <= hoy
        )

    def to_dict(self):
        """Representación JSON usada por la API REST."""
        return {
            "id": self.id,
            "titulo": self.titulo,
            "descripcion": self.descripcion,
            "prioridad": self.prioridad,
            "estado": self.estado,
            "fecha_limite": self.fecha_limite.isoformat() if self.fecha_limite else None,
            "categoria": self.categoria,
            "vencida": self.esta_vencida(),
            "creada_en": self.creada_en.isoformat() if self.creada_en else None,
            "actualizada_en": self.actualizada_en.isoformat() if self.actualizada_en else None,
        }

    def __repr__(self):
        return f"<Task {self.id} {self.titulo!r}>"


class Subtarea(db.Model):
    """Un paso del checklist de una tarea (por ejemplo, "Hacer las diapositivas")."""

    __tablename__ = "subtareas"

    id = db.Column(db.Integer, primary_key=True)
    tarea_id = db.Column(
        db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    texto = db.Column(db.String(200), nullable=False)
    hecha = db.Column(db.Boolean, nullable=False, default=False)
    creada_en = db.Column(db.DateTime(timezone=True), nullable=False, default=_ahora)

    tarea = db.relationship("Task", back_populates="subtareas")

    def to_dict(self):
        return {"id": self.id, "tarea_id": self.tarea_id, "texto": self.texto, "hecha": self.hecha}

    def __repr__(self):
        return f"<Subtarea {self.id} {self.texto!r}>"


class Cambio(db.Model):
    """Una entrada del historial de una tarea: qué pasó y cuándo."""

    __tablename__ = "cambios"

    id = db.Column(db.Integer, primary_key=True)
    tarea_id = db.Column(
        db.Integer, db.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    fecha = db.Column(db.DateTime(timezone=True), nullable=False, default=_ahora)
    # creada | editada | estado | subtarea
    accion = db.Column(db.String(20), nullable=False)
    detalle = db.Column(db.String(255), nullable=False, default="")

    tarea = db.relationship("Task", back_populates="cambios")

    def to_dict(self):
        return {
            "id": self.id,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "accion": self.accion,
            "detalle": self.detalle,
        }

    def __repr__(self):
        return f"<Cambio {self.id} {self.accion}>"
