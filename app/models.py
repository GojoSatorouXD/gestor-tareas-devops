"""Modelo de datos: la tabla de tareas."""

from datetime import date, datetime, timezone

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
    return datetime.now(timezone.utc)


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

    def esta_vencida(self, hoy=None):
        """Una tarea está vencida si su fecha límite ya pasó y no está completada."""
        hoy = hoy or date.today()
        return (
            self.fecha_limite is not None
            and self.estado != "completada"
            and self.fecha_limite < hoy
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
