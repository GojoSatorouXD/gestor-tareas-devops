# Política de seguridad

## Controles automáticos (DevSecOps)

| Riesgo | Herramienta | Dónde se ejecuta | ¿Bloquea? |
|--------|-------------|------------------|-----------|
| Secretos o credenciales en el código o el historial | **Gitleaks** | `ci-cd.yml` → job `seguridad` | Sí: si encuentra un secreto, la imagen no se publica |
| Vulnerabilidades en dependencias de Python | **Trivy** (`fs`) | `ci-cd.yml` → job `seguridad` | Sí: HIGH/CRITICAL con corrección disponible |
| Vulnerabilidades en la imagen Docker (SO + librerías) | **Trivy** (`image`) | `ci-cd.yml` → job `build-y-publicar` | Sí: CRITICAL con corrección disponible (HIGH se reporta) |
| Errores de seguridad en el código (SAST) | **CodeQL** | `codeql.yml` | Reporta en *Security → Code scanning* |
| Dependencias desactualizadas o vulnerables | **Dependabot** | `.github/dependabot.yml` | Abre PRs automáticos que pasan por el CI |

Los resultados de Gitleaks, Trivy y CodeQL se publican en **Security → Code scanning**.

## Buenas prácticas aplicadas
- Ningún secreto en el código: todo se configura con variables de entorno (`.env.example`).
- `.env` está en `.gitignore`.
- La imagen corre con un usuario sin privilegios (`appuser`), no como root.
- La imagen aplica los parches de seguridad del sistema operativo al construirse.
- Los workflows usan permisos mínimos (`contents: read`) y piden más solo donde hace falta.

## Reportar una vulnerabilidad
Abre un *issue* privado (Security → Report a vulnerability) o escribe a los integrantes del equipo.
