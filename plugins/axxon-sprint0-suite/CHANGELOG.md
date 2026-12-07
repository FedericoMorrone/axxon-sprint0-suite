# Changelog — Axxon Sprint0 Suite

## v0.1.0 (2026-08-05)

Primera versión empaquetada como plugin de Claude Cowork.

- `d365-requirements-analyst`: convertido desde spec YAML propio a `SKILL.md` real.
- `bpc-analyser`: ya venía en formato válido; corregido nombre (`bpc-analyzer` → `bpc-analyser`)
  y separado el árbol completo del BPC a `references/bpc-tree.md`.
- Excluidas deliberadamente: `licensing-analyser`, `rfp-manager`, `d365crm-resoruces-estimator`
  (no son Sprint 0 en la metodología de Axxon).

## v0.2.0 (2026-08-07)

- Nueva skill `refinement-prep`: prepara el brief de una sesión de refinamiento (funcional,
  técnica, o combinada) para una Épica, con hipótesis de fit-gap y preguntas puntuales —
  nunca respuestas, nunca afirma cómo trabaja el cliente.
- Vendorizado `ado_client.py` desde `axxon-ado-connector` (4to consumidor) — uso exclusivo de
  solo lectura, nunca escribe en Azure DevOps.
- Nuevo script `fetch_epic_context.py`: trae el estado real de una Épica + sus Stories hijas
  desde Azure DevOps (por si cambiaron desde que `backlog-seeder` las creó en Fase 0).

## v0.3.0 (2026-08-07)

- Nueva skill `fdd-builder` (renombrada desde `armado-de-fdd` para respetar la convención de
  nombres en inglés de todo el ecosistema — ver decisión de naming): genera el Documento de
  Diseño Funcional en Word para un GAP específico, con la plantilla de marca Axxon real.
  Plantilla neutralizada (cliente/GAP/autor de ejemplo reemplazados por placeholders
  genéricos), `schema_name()` actualizado a prefijo `axx_`.
- Fusionada `analisis-funcional-dynamics365` dentro de `d365-requirements-analyst` (Paso 7
  nuevo: descomposición en Historias de Usuario + Tareas + Gherkin AC + consideraciones D365)
  — se descartó mantenerlas separadas por solapamiento de triggers.
- Confirmado: FDD y Blueprint general son documentos independientes, distinto propósito.

## v0.4.0 (2026-08-07)

- Nuevas skills para el ciclo de recalibración de esfuerzo: `backlog-refiner` (escribe
  Historias reales en ADO reemplazando candidatas, con story points confirmados por el
  equipo — nunca inventados), `fit-gap-rollup` (agrega clasificación fit/gap, Markdown),
  `effort-recalibration` (compara peso de Fase 0 vs. real de Fase 1, agregado del proyecto).
- Vendorizado `ado_client.py` en las 3 (5to, 6to, y 7mo consumidor de `axxon-ado-connector`).
- `backlog-seeder` (en `axxon-strategize-suite`) ajustado para guardar el peso original de
  Fase 0 como tag `fase0-peso-{n}` en la Épica — sin esto no había línea base para comparar.
- Todas las skills nuevas probadas con datos simulados (sin acceso real a Azure DevOps desde
  el entorno de desarrollo) — validación de sintaxis, lógica de agregación, y casos límite
  (Épicas sin línea base de Fase 0).

## v0.5.0 (2026-08-07)

- Nueva skill `blueprint-builder`: genera el **Solution Blueprint** (cierre formal de Fase 1)
  como HTML con marca Axxon 2025, estructurado según las 10 áreas oficiales del Solution
  Blueprint Review de Microsoft Success by Design (Program, Application, Data, Integration,
  Test, Business Process, Security, ALM, Environment & Capacity, Intelligence strategy —
  confirmadas contra learn.microsoft.com/dynamics365/guidance/fasttrack/solution-workshops).
- Enfoque mixto: 2 áreas (Business Process, Environment & Capacity) se auto-completan leyendo
  Azure DevOps y `.d365-project.md`; las otras 8 las sintetiza Claude a partir de Kickoff
  Brief, FDDs ya generados, notas y transcripciones.
- Nuevo estado `requiere-intervencion-humana`, distinto del `[Pendiente]` normal de
  `fdd-builder` — señala explícitamente que Fase 1 no debería darse por cerrada sin resolver
  esa área. El documento nunca se genera con un área en blanco sin haber preguntado antes.
- `sprint0-analyst`: handoff a Fase 2 actualizado — el Blueprint ya no es un pendiente, es la
  skill de cierre real.

## v0.6.0 (2026-11-04)

Contrato ADO entre roles (ver `axxon-dataverse-agent/docs/ado-contract.md` y ADR-005 de ese
repo).

- `backlog-refiner`: campos opcionales por Historia `procode_candidato` (→ tag
  `procode-candidato`, hipótesis de Fase 1 — la decisión la toma `build-approach-advisor` al
  planificar) y `us_tecnica` (→ tag `us-tecnica`). Los tags se escriben juntos separados por
  `; `; `fit-gap-rollup`, `effort-recalibration` y `blueprint-builder` siguen leyendo la
  clasificación igual (búsqueda por substring del tag `fit-gap-*`).

## v0.7.0 (2026-11-04)

- **Process template (hallazgo H-10):** se elimina el supuesto Agile (`User Story` +
  `StoryPoints`). Ver contrato ADO §9 (`axxon-dataverse-agent/docs/ado-contract.md`).
  - `process_map.py` vendorizado en las 5 carpetas `scripts/`.
  - `refine_epic.py`: `--process` obligatorio; crea el requerimiento del proceso con su campo
    de esfuerzo; retira candidatas según el proceso (Removed / Closed en CMMI / tag
    `reemplazada-fase1` en Basic). **Fix:** antes retiraba *todos* los hijos de la Épica —
    correrlo dos veces retiraba requerimientos ya refinados; ahora solo los que no tienen
    `fit-gap-*` ni `reemplazada-fase1` y no están cerrados.
  - `build_fitgap_rollup.py`, `build_recalibration.py`, `build_blueprint_html.py`: WIQL por
    categoría de requerimiento; esfuerzo leído de StoryPoints / Effort / Size.
  - `fetch_epic_context.py`: esfuerzo leído según el proceso.
- **`fdd-builder` (hallazgo H-03):** la descripción se cortaba en "…Segoe UI, azul" porque
  `#000FC4` sin comillas inicia un comentario YAML. Corregido con bloque `>-`.
- **Descripciones de skills acortadas (hallazgo H-02):** Claude Code carga en cada turno un
  listado de skills con presupuesto de caracteres (~1% del contexto) y, si se excede,
  descarta las descripciones de las skills menos usadas — verificado en la documentación
  oficial y en una sesión real, donde las skills de este paquete aparecían sin descripción
  (afecta la activación automática). Se reescribieron a < 300 caracteres, caso de uso
  principal primero, en bloque YAML `>-`. Total de las 35 skills axxon: 26.540 → ~6.400
  caracteres.

## v0.7.1 (2026-11-30)

- **Referencias empaquetadas (AB#45558).** Lo que se instala de un plugin es solo su carpeta
  `plugins/<plugin>/`: las rutas a `docs/` de la raíz del repo o a ADR de otro repo no existían en
  la máquina del consultor. Ahora las skills apuntan a copias dentro del plugin.
- Nuevo `references/ado-contract.md` (copia generada). `backlog-refiner`, `refine_epic.py` y los 5
  `process_map.py` apuntan ahí.
- `blueprint-builder`: la decisión de ALM (DEV por el agente, TEST/PROD solo por pipeline con gate,
  un Project de ADO por cliente) queda escrita en el `SKILL.md`, sin depender de ADR de otro repo.

## v0.7.2 (2026-12-02)

- **`fdd-builder`: guía y generador alineados (AB#45562).**
  - `references/secciones_guia.md` reescrita sobre la estructura de `build_fdd_html.py`, sin
    referencias a la plantilla Word.
  - El generador ahora renderiza lo que la guía pedía y faltaba: versión en Revisiones, opciones
    habilitar/deshabilitar por tabla, access teams y privilegios misceláneos, mapeo de campos en
    Informes, mapeo y request/response en Integración, mapeo, criterios de éxito y contingencia en
    Migración, y el autor en la portada.
  - **Prefijo del publisher del proyecto**, no `new`: `prefijo_desde_proyecto()` lo lee de
    `## Publisher prefix` de `.d365-project.md` y `schema_name()` propone los nombres de esquema con
    la convención de la guía. Sin prefijo, quedan pendientes.
  - Los datos faltantes se muestran como pendientes (antes algunos salían como "—" o como "No").
  - Corrige un bug: en Revisiones, sin autor, el aviso de pendiente salía como HTML escapado.
  - Docstring con la marca que realmente aplica (Bebas Neue / Segoe UI, #000FC4).
- `process_map.py` (5 copias): fuente del tipo y del campo de esfuerzo por proceso verificada con la
  API de procesos de Azure DevOps (AB#45560). Copia del contrato ADO regenerada.

## v0.7.3 (2026-12-02)

- **`d365-requirements-analyst`: Paso 6 ejecutable u omitible (AB#45563).** Indica dónde está la
  librería de propuestas técnicas (`## Ruta documental` de `.d365-project.md`) y cómo leerla (carpeta
  local, o URL solo con un conector de SharePoint/OneDrive en la sesión). Sin ruta, con `N/A` o sin
  acceso, el paso se omite sin bloquear y el output lo registra en "Riesgos, supuestos, y gaps".

## v0.7.4 (2026-12-02)

- **`d365-requirements-analyst`: el Paso 5 queda como señal de licenciamiento (AB#45580).** Por
  ADR-004 el licenciamiento es preventa: el paso solo marca el impacto (Base, Attach, Add-on o
  Unknown), sin cantidades, precios ni SKUs, y deriva a preventa lo que haga falta.
- **Sello de versión en los entregables (AB#45582).** El HTML de `fdd-builder`, `blueprint-builder`
  y `effort-recalibration` termina con "Generado con {skill} · {plugin} v{versión} · {fecha}",
  leído del `plugin.json`.

## v0.7.5 (2026-12-02)

- **`fdd-builder`: borradores de diagrama con Mermaid embebido (AB#45578).** Las secciones 6
  (procesos) y 12 (integración) dibujan un borrador a partir de los pasos y de los componentes
  (en el orden listado), marcado como borrador para revisar; o usan el código de
  `diagrama_mermaid` si viene en los datos. Mermaid 12.3.0 (MIT) va en
  `assets/vendor/mermaid/` con su licencia, verificado contra el hash publicado del paquete de
  npm, y se embebe **solo** en los FDD que tienen diagramas (+5,5 MB): sin internet ni CDN.
  Sin JavaScript (conversores a PDF viejos) queda visible el código del diagrama.

## v0.7.6 (2026-12-02)

- Copia del contrato ADO regenerada (v1.1): tag `fase0-peso-{n}` y `backlog-{id local}` en §3 y
  sección §10 «Backlog local» (FEAT-001, AB#45961).
- `backlog-refiner/scripts/backlog_local.py`: copia generada del módulo del backlog local (lo usará
  T-4 de FEAT-001).

## v0.7.7 (2026-12-02)

- **`d365-requirements-analyst`: criterios Dado/Cuando/Entonces e Historias en el backlog local
  (FEAT-001 T-3, AB#45996).**
  - Los criterios de aceptación pasan a bloque Dado / Cuando / Entonces (un escenario por caso, «Y»
    para pasos extra), el formato del contrato ADO §10. Formato y ejemplo actualizados.
  - Paso 8 nuevo: la skill dice en qué fuente trabaja; sin ADO (o con un backlog local pendiente)
    guarda las Historias reales en `.d365-backlog/backlog.json` (tipo `real`, criterios
    estructurados, `reemplaza` opcional, sin inventar `fit_gap` ni esfuerzo) y siempre valida con la
    copia de `backlog_local.py` del plugin (la de `backlog-refiner`), que regenera la vista.
  - Resuelve la US 45570.

## v0.7.8 (2026-12-07)

- **`d365-requirements-analyst`: regla de la fuente alineada con el contrato §10 (revisión del
  PR 4634, AB#45996).** ADO cuenta como disponible solo si el MCP **responde** (no alcanza con que
  la tool esté cargada). Con fuente ADO y un backlog local con ítems sin publicar, la skill ya no
  sigue escribiendo en local: ofrece `backlog-publisher` y espera, para que el backlog no quede
  partido entre local y ADO.

