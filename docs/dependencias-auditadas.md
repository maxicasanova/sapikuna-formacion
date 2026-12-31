# Dependencias auditadas

Registro de cada dependencia agregada o cambiada, según el skill `dependency-security-check`.

## kombu 5.6.2 — 2026-12-11
- **Tipo**: Python (transitiva de `celery==5.4.0`, ahora fijada explícitamente)
- **Motivo**: sin pin, pip instalaba kombu 5.7.0, que exige `redis>=6.1` y aborta con `VersionMismatch` frente a `redis==5.2.1`: el worker y el beat de Celery no podían conectarse a Redis (emails y vencimiento de reservas no corrían). Detectado por el CI del bloque 5.
- **Alternativa descartada**: subir `redis` a 6.x (cambio mayor que además afecta a `django-redis`).
- **Resultado auditoría CVE**: `pip-audit` sobre `requirements/base.txt` + `prod.txt`, en el CI (el entorno local no tiene red a PyPI).
- **Antigüedad de la versión**: publicada el 29/12/2025 (casi un año).
- **Repo verificado**: sí — https://github.com/celery/kombu (mismo proyecto que mantiene Celery).
- **Changelog presente**: sí — 5.6.2 incluye "Fix credential_provider compatibility with redis-py < 5.3.0".
- **Lockfile con hashes**: pendiente (el proyecto todavía no usa `pip-compile --generate-hashes`).
- **Decisión**: instalado, con OK del usuario (2026-12-11).

## Django 5.2.20 (antes 5.1.4) — 2026-12-11
- **Tipo**: Python
- **Motivo**: `pip-audit` en el CI encontró 20 vulnerabilidades conocidas en 5.1.4 (entre ellas PYSEC-2025-*, PYSEC-2026-3717/4035 y GHSA-923m/h7pc/8cjm/3h9f/crhf/8qcx). La serie 5.1 ya no recibe parches; 5.2 es LTS (soporte hasta abril de 2028).
- **Resultado auditoría CVE**: `pip-audit` en el CI después del cambio.
- **Antigüedad de la versión**: publicada el 2/12/2026 (9 días). Se pasó de 5.2.18 a 5.2.20 porque `pip-audit` marcó 9 vulnerabilidades en 5.2.18 (2 de severidad alta, entre ellas una inyección SQL en los lookups `range`/`in`).
- **Repo verificado**: sí — https://github.com/django/django (release notes oficiales en docs.djangoproject.com).
- **Changelog presente**: sí — release notes de 5.2 y de cada parche 5.2.x.
- **Lockfile con hashes**: pendiente.
- **Decisión**: instalado, con OK del usuario (2026-12-11).

## djangorestframework 3.18.3 (antes 3.15.2) — 2026-12-11
- **Tipo**: Python
- **Motivo**: `pip-audit` encontró 5 vulnerabilidades en 3.15.2 (PYSEC-2026-3827/3828, GHSA-33wh-fxxf-88vv, GHSA-3547-9m27-7rxg, GHSA-xw6w-gcfp-cf8m), corregidas en 3.18.2.
- **Resultado auditoría CVE**: `pip-audit` en el CI después del cambio.
- **Antigüedad de la versión**: posterior al 9/10/2026 (3.18.2), con más de 72 h.
- **Repo verificado**: sí — https://github.com/encode/django-rest-framework (publicación con attestation desde el workflow oficial del repo).
- **Changelog presente**: sí — release notes de la serie 3.16–3.18.
- **Lockfile con hashes**: pendiente.
- **Decisión**: instalado, con OK del usuario (2026-12-11).

## rclone 1.76.0 (imagen Docker oficial `rclone/rclone:1.76.0`) — 2026-12-12
- **Tipo**: imagen Docker (servicio `backup-drive`); no se instala nada en la imagen del backend.
- **Motivo**: copia cifrada de los backups de la base a Google Drive (pedido del usuario: copia fuera del servidor).
- **Resultado auditoría CVE**: 2026 tuvo muchas vulnerabilidades en rclone, casi todas en `serve`, `rcd`/`rc` y backends que no se usan acá. La 1.76.0 es posterior a todas las correcciones publicadas (1.73.5, 1.74.3, 1.75.0, 1.75.1, 1.75.2). El servicio solo usa `copy`, `check` y `delete` contra Drive con crypt, sin servidor `rc` ni `serve`.
- **Antigüedad de la versión**: publicada el 6/11/2026 (más de un mes).
- **Repo verificado**: sí — https://github.com/rclone/rclone (releases firmados con GPG por el mantenedor) e imagen oficial `rclone/rclone` en Docker Hub.
- **Changelog presente**: sí — https://forum.rclone.org/t/rclone-release-v1-76-0/54456 y rclone.org/changelog.
- **Lockfile con hashes**: tag de versión fija (pendiente: fijar también por digest `@sha256:` al desplegar).
- **Superficie**: sin root (uid 70), backups montados en solo lectura, credenciales solo en `.env.backup-drive`, permiso de Drive `drive.file` (solo ve lo que crea).
- **Decisión**: instalado, con OK del usuario ("me gusta una copia al drive", 2026-12-12).

---

**Nota sobre el paso `pip-audit` del CI:** audita también las dependencias transitivas que no están fijadas, así que el CI puede ponerse en rojo sin ningún cambio en el repo cuando se publica un CVE nuevo. Es a propósito: se resuelve con una actualización auditada con este mismo procedimiento.

## node:22-slim (antes node:22-alpine) — 2026-12-12
- **Tipo**: imagen Docker, variante de la misma imagen oficial `node:22`. Solo en las etapas `deps`, `dev` y `build` de `frontend/Dockerfile`. La imagen final de producción no cambia (`nginxinc/nginx-unprivileged:1.27-alpine`, que solo recibe `dist`).
- **Motivo**: `package-lock.json` solo fija binarios nativos `linux-x64-gnu`. En Alpine (musl) faltaba `@rollup/rollup-linux-x64-musl` y Vite no arrancaba (PR #22).
- **Resultado auditoría CVE**: sin dependencias npm nuevas ni cambiadas. Debian slim trae más paquetes de sistema que Alpine, pero no forman parte de lo que se sirve en producción.
- **Repo verificado**: sí, imagen oficial de Docker Hub (https://hub.docker.com/_/node).
- **Lockfile con hashes**: tag de versión mayor (pendiente: fijar por digest `@sha256:` al desplegar). `frontend/package-lock.json` tiene `resolved` e `integrity` del registro oficial en todos los paquetes desde 2026-12-12, así que `npm ci` verifica cada hash.
- **Decisión**: cambiado a pedido del usuario (arreglo del frontend en Docker, 2026-12-12).

## pillow 13.0.0 — 2026-12-12
- **Tipo**: Python
- **Resultado auditoría CVE**: verificada con pip-audit en el CI (`requirements/base.txt`). Los CVE de 2026 (FITS, PSD, fuentes, McIdas, PDF) están corregidos en la 12.3.0 o antes.
- **Herramienta usada**: pip-audit (CI)
- **Antigüedad de la versión**: publicada el 2026-10-16 (~2 meses)
- **Repo verificado**: sí — https://github.com/python-pillow/Pillow (organización oficial, releases trimestrales con notas)
- **Changelog presente**: sí — https://pillow.readthedocs.io/en/stable/releasenotes/
- **Lockfile con hashes**: pendiente (igual que el resto de `requirements/`)
- **Decisión**: instalado, con OK explícito del usuario
- **Motivo de instalación**: validar y volver a codificar las fotos y el material subidos desde el panel. Elimina metadatos y cualquier contenido escondido.
- **Reducción de superficie**: `Image.open(..., formats=["JPEG", "PNG", "WEBP"])`, así nunca se usan los parsers de PSD, FITS, PDF, fuentes, etc. Tiene un tope de píxeles y las advertencias de "decompression bomb" se tratan como error.
- **Excepción en el CI (2026-12-31)**: `pip-audit` ignora solo GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940 (MODERATE, publicada el 2026-12-22), con OK explícito del usuario. Es una caída del proceso al dividir con `ImageMath` sobre una imagen TIFF armada a propósito. No nos alcanza: el código no usa `ImageMath` y solo abre JPEG, PNG y WEBP. No hay versión corregida (la última es la 13.0.0). **Sacar la excepción y actualizar Pillow apenas salga**; mientras tanto, no usar `ImageMath` ni aceptar TIFF.

## google-auth 2.63.3 — 2026-12-13
- **Tipo**: Python
- **Resultado auditoría CVE**: sin vulnerabilidades (OSV.dev, consulta por versión). Mismo resultado para las transitivas nuevas, todas fijadas en `base.txt`: cryptography 51.0.1, pyasn1 0.6.5, pyasn1-modules 0.4.2, cffi 2.1.1 (2026-08-03) y pycparser 3.12 (2026-10-22). `requests` ya estaba en el proyecto. Falta que pip-audit lo confirme en el CI cuando se agregue a `requirements/base.txt`.
- **Herramienta usada**: OSV.dev API (pip-audit en el contenedor no llega a internet por el antivirus del equipo de desarrollo; corre en el CI)
- **Antigüedad de la versión**: publicada el 2026-12-04 (~9 días). Se descartó la 2.63.5 (2026-12-10, menos de 72 h). La 2.63.4 (2026-12-08) quedó en la ventana de precaución. Ninguna de las dos corrige nada de la verificación de ID tokens: sus cambios son de cuentas de servicio y de Cloud Run.
- **Repo verificado**: sí — https://github.com/googleapis/google-cloud-python/tree/main/packages/google-auth (organización oficial de Google). El tag `google-auth-v2.63.3` existe y tiene release notes.
- **Changelog presente**: sí (release notes por versión en GitHub)
- **Lockfile con hashes**: pendiente (igual que el resto de `requirements/`)
- **Decisión**: instalado, con OK explícito del usuario (2026-12-13)
- **Motivo de instalación**: "Iniciar sesión con Google". El backend verifica la firma, la audiencia (nuestro client ID), el emisor y la expiración del ID token que entrega el botón de Google Identity Services. Solo se usa `google.oauth2.id_token.verify_oauth2_token`; no se usan credenciales de servicio ni APIs de Google.
