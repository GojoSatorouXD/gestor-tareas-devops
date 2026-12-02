"""Versión de la aplicación (versionado semántico: MAYOR.MENOR.PARCHE).

- MAYOR: cambios que rompen la API o el despliegue.
- MENOR: funcionalidades nuevas compatibles.
- PARCHE: correcciones de errores.

Al publicar una versión: se actualiza este número y CHANGELOG.md, se fusiona a main
y se crea el tag vX.Y.Z (el CI verifica que el tag coincida con este archivo).
"""

__version__ = "1.0.0"
