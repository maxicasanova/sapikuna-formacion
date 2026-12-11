# Skill: dependency-security-check

## Activación
Este skill se activa SIEMPRE que se vaya a instalar o agregar una librería nueva:
- Python: `pip install`, `poetry add`, editar `requirements/*.txt`
- JavaScript: `npm install`, `yarn add`, editar `package.json`

Se activa tanto si lo pide el usuario como si Claude lo propone.

---

## Límite de pip-audit / npm audit / OSV.dev

> **IMPORTANTE — leer antes de ejecutar cualquier auditoría.**

`pip-audit`, `npm audit` y OSV.dev detectan vulnerabilidades **ya conocidas y publicadas como CVE**. No detectan:

- Paquetes **recién comprometidos** (ventana de horas/días antes de que aparezca un CVE)
- **Typosquatting** (`requets` en lugar de `requests`, `djang0` en lugar de `django`)
- **Dependency confusion** (paquete interno que colisiona con uno público malicioso)

Los ataques de cadena de suministro de 2026 se propagaron principalmente en las **primeras horas tras publicarse la versión maliciosa**, mucho antes de que existiera un CVE que las herramientas automáticas pudieran detectar. Las verificaciones adicionales de las secciones 2, 3 y 4 son complementarias, no redundantes.

---

## Procedimiento obligatorio

### 1. Auditoría de vulnerabilidades conocidas (pip-audit / npm audit / OSV.dev)

**Python:**
```bash
# Instalar pip-audit si no está disponible
pip install pip-audit

# Auditar la librería específica (crear env temporal si es necesario)
pip-audit --requirement <(echo "<paquete>==<version>")

# O auditar todas las dependencias del proyecto
pip-audit -r requirements/base.txt
```

**JavaScript:**
```bash
# Agregar el paquete al package.json sin instalar, luego auditar
npm install --package-lock-only <paquete>
npm audit

# Alternativa con mejor detalle
npx better-npm-audit audit
```

**Consulta adicional OSV.dev (cuando hay dudas):**
- URL: https://osv.dev/list?ecosystem=PyPI&q=<paquete>
- URL: https://osv.dev/list?ecosystem=npm&q=<paquete>

---

### 2. Verificación de antigüedad de la versión (ventana de riesgo de supply chain)

Antes de instalar, consultar la fecha de publicación de la versión específica:

**Python — PyPI:**
```bash
# La fecha aparece en el campo "upload_time" de cada archivo
curl -s https://pypi.org/pypi/<paquete>/<version>/json | python3 -m json.tool | grep upload_time
```

**JavaScript — npm:**
```bash
npm view <paquete>@<version> time --json
# O más directo:
npm view <paquete> time.<version>
```

**Regla:**

| Antigüedad de la versión | Acción |
|--------------------------|--------|
| **< 72 horas** | **DETENER. Marcar como "reciente" y avisar al usuario antes de continuar.** No instalar automáticamente. |
| 72 horas – 7 días | Proceder con precaución. Mencionar la fecha al usuario en el reporte. |
| > 7 días | Proceder normalmente (continúan aplicando las demás verificaciones). |

La ventana de 72 horas es el período de mayor riesgo: es cuando los atacantes de cadena de suministro publican versiones maliciosas antes de ser detectados. Pasado ese período, la comunidad y los escáneres automatizados suelen haber reaccionado.

---

### 3. Verificación de salto de versión y consistencia con el repositorio

Para cualquier versión que se vaya a instalar, verificar:

**a) ¿Existe un changelog o release notes para esta versión?**
- Python: buscar `CHANGELOG`, `HISTORY`, `CHANGES` en el repo o en PyPI (sección "Release history")
- npm: buscar en el repo GitHub o en `npm view <paquete> changelog`
- Si no existe ningún changelog para el salto de versión y el cambio es mayor (ej: 1.x → 2.x, o salto de más de 5 versiones patch), **avisar al usuario**.

**b) ¿El repositorio GitHub vinculado al paquete es consistente con lo publicado?**

Verificar que:
1. El paquete en PyPI/npm tiene un link al repo (`Home-page`, `Source` o `repository` en package.json)
2. El repo existe y es el mismo que siempre (no fue transferido ni renombrado recientemente sin anuncio)
3. El tag de la versión instalada existe en el repo (`git tag vX.Y.Z`)
4. Los archivos publicados en PyPI/npm corresponden razonablemente a lo que está en el repo (no hay código adicional sin fuente visible)

```bash
# Ver metadata completa de un paquete Python
pip show <paquete>
curl -s https://pypi.org/pypi/<paquete>/json | python3 -m json.tool | grep -E '"home_page"|"project_url"'

# Ver metadata de npm
npm view <paquete> repository
```

**Señales de alerta que requieren avisar al usuario antes de continuar:**
- El repo fue transferido a otro owner recientemente
- El tag de la versión no existe en el repo
- No hay commits recientes en el repo pero sí hay una versión nueva publicada
- La descripción o el nombre del paquete difieren ligeramente del que se quería instalar (posible typosquatting)

---

### 4. Lockfile con hashes — integridad garantizada

**Esta sección aplica tanto al instalar como al revisar el estado actual del proyecto.**

#### Python — requirements con hashes

Todas las dependencias deben estar fijadas con hashes en el lockfile:

```bash
# Generar requirements con hashes (usando pip-compile de pip-tools)
pip-compile --generate-hashes requirements/base.in -o requirements/base.txt

# Instalar verificando hashes exactos — falla si no coincide
pip install --require-hashes -r requirements/base.txt
```

El CI debe fallar si el lockfile no coincide con lo que se instalaría:
```bash
pip-compile --dry-run --generate-hashes requirements/base.in | diff - requirements/base.txt
```

#### JavaScript — package-lock.json commiteado

- `package-lock.json` **debe estar commiteado** en el repositorio. Si no está, crearlo:
  ```bash
  npm install --package-lock-only
  git add package-lock.json
  ```
- Instalar siempre con:
  ```bash
  npm ci  # usa el lockfile exacto, falla si hay discrepancia
  # NO usar: npm install (puede actualizar versiones silenciosamente)
  ```
- El CI debe usar `npm ci`, nunca `npm install`.

**Nunca actualizar versiones de forma automática o silenciosa.** Cualquier actualización de dependencia debe ser:
1. Intencional y explícita (`npm update <paquete>` o editar el `.in`/`package.json` manualmente)
2. Auditada con este mismo skill completo (pasos 1–3)
3. Registrada en `docs/dependencias-auditadas.md`

---

### 5. Evaluación final y decisión

| Resultado combinado | Acción |
|---------------------|--------|
| CVE CRITICAL / HIGH | **NO instalar.** Reportar, buscar alternativa, esperar decisión explícita del usuario. |
| CVE MODERATE | Informar al usuario, recomendar alternativa si existe. Puede proceder con confirmación explícita. |
| Versión < 72hs | **DETENER.** Avisar al usuario. No instalar hasta su confirmación. |
| Señal de alerta en repo/changelog | Avisar al usuario antes de continuar. |
| CVE LOW / NONE + versión > 72hs + repo consistente | Puede proceder. Registrar igual. |

---

### 6. Registrar en docs/dependencias-auditadas.md

Agregar una entrada con este formato:

```markdown
## <paquete> <version> — <fecha YYYY-MM-DD>
- **Tipo**: Python / JavaScript
- **Resultado auditoría CVE**: sin vulnerabilidades / MODERATE: CVE-XXXX-XXXX / etc.
- **Herramienta usada**: pip-audit x.x.x / npm audit
- **Antigüedad de la versión**: X días desde publicación (<fecha de publicación en PyPI/npm>)
- **Repo verificado**: sí — <URL> / no aplica
- **Changelog presente**: sí / no (motivo por el que se procedió de todas formas)
- **Lockfile con hashes**: sí / pendiente
- **Decisión**: instalado / rechazado / instalado con pin a versión X por CVE-XXXX / en espera de confirmación del usuario
- **Motivo de instalación**: <para qué se usa esta librería>
```

---

## Herramientas requeridas

```
# requirements/dev.txt
pip-audit>=2.7
pip-tools>=7.0   # para pip-compile --generate-hashes
```

Para JS, `npm audit` y `npm ci` vienen incluidos con npm (no requieren instalación extra).

---

## Notas
- No saltear este proceso aunque la librería "sea conocida y confiable" — las vulnerabilidades y compromisos pueden aparecer en versiones específicas.
- Si pip-audit no está disponible en el entorno, instalarlo primero antes de continuar.
- El registro en `docs/dependencias-auditadas.md` es obligatorio incluso si no hay vulnerabilidades ni alertas.
- pip-audit y npm audit **no reemplazan** las verificaciones de antigüedad, repo y lockfile — operan en capas distintas de riesgo.
