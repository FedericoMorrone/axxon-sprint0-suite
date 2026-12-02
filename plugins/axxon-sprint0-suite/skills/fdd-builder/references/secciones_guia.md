# Guía de llenado por sección — FDD

Cómo pasar lo que aportan las Historias de Usuario y las notas del usuario al diccionario
`data` que recibe `scripts/build_fdd_html.py` (`render_fdd(data)`). Cada sección indica la
**clave** del diccionario y qué va en ella. La estructura completa, con un ejemplo, está en el
docstring del script.

> **Regla transversal:** lo que las notas no cubren **no se completa**. Se omite la clave (o se
> deja en `None`) y el FDD muestra `[Pendiente de definir con el cliente]`. Si algo es ambiguo,
> escribí `[VERIFICAR: {detalle concreto}]` como valor. Si una sección no aplica al GAP, poné
> como texto "No aplica para este GAP" y una breve justificación. Nunca inventar datos.

---

## 1. Portada

| Clave | Qué es | De dónde sale |
|---|---|---|
| `gap_id` *(obligatorio)* | ID del GAP | "GAP-200", "gap 045"… |
| `gap_nombre` *(obligatorio)* | Nombre del GAP | Nombre del proceso o funcionalidad |
| `cliente` *(obligatorio)* | Cliente | Razón social o nombre del cliente |
| `proyecto_id` | ID del proyecto | Solo si las notas lo dicen |
| `fecha` | Fecha del documento | Hoy, salvo que el usuario indique otra |
| `autor` | Consultor | Nombre en las notas o de quien pide el FDD; nunca inventado |

Sin `gap_id`, `gap_nombre` o `cliente`, `render_fdd()` falla con `ValueError`.

## 2. Lista de actualizaciones y revisiones — `revisiones`

Lista de `{"fecha", "version", "autor", "detalle"}`. Si no se pasa, el script arma la primera
fila con `fecha`, versión `1.0`, `autor` y "Creación del documento".

## 3. Introducción — `introduccion`

Texto libre con el contexto general del GAP (encuadre del programa, objetivo). Si las notas
no lo aportan, se omite.

## 4. Alcance — `alcance`

- `incluye`: lista de lo que entra en el GAP.
- `no_incluye`: lista de lo que queda fuera.
- `referencia_fitgap`: referencia al análisis FIT-GAP si existe (ej. `GAP-200`).

## 5. Estructura organizativa y responsabilidades — `estructura_organizativa`

Lista de `{"area", "responsabilidad"}`: áreas o roles funcionales (Ventas, Supervisor,
Aprobador…) y cómo participan (quién crea, aprueba, consulta). Es la base de la sección 8.

## 6. Descripción de procesos de negocio — `procesos_negocio`

Lista de procesos `{"nombre", "pasos"}`, con `pasos` = `{"id", "descripcion", "reglas"}`
numerados en orden (1, 2, 3…). Si las notas describen un flujo, traducirlo a pasos
discretos.

**Diagrama de flujo:** el script dibuja un **borrador** Mermaid con los pasos en orden
(marcado como tal en el FDD). Si las notas traen un flujo con decisiones o ramas, pasalo ya
escrito en `diagrama_mermaid` (código Mermaid) dentro del proceso: se usa tal cual. Sin pasos,
queda el lugar del diagrama marcado.

## 7. Diseño de la solución arquitectónica — `diseno_arquitectonico`

### 7.1 Modelo conceptual — `modelo_datos`

Texto libre: entidades y relaciones (1:N, N:N), escalabilidad y rendimiento, índices
recomendados, retención y archivado.

### 7.2 Estructura de tablas — `tablas`

Una entrada por tabla: `{"nombre", "opciones", "campos"}`.

- `opciones`: lista de `{"opcion", "valor", "comentarios"}` con `valor` = `Habilitar` o
  `Deshabilitar` (auditoría, notas, actividades, detección de duplicados, etc.). Solo las que
  las notas mencionan.
- `campos`: lista de `{"display", "schema", "tipo", "requerido", "solo_lectura",
  "buscable", "notas"}`. `requerido`, `solo_lectura` y `buscable` son `True`/`False`; si
  no se sabe, se omiten y quedan pendientes (no se asume "No").

### Prefijo y nombres de esquema

El prefijo **es el del publisher del proyecto**: se toma de la sección `## Publisher prefix`
de `.d365-project.md` con `prefijo_desde_proyecto()` y se pasa en `data["prefijo_publisher"]`.
**No hay prefijo por defecto.** Si el proyecto no lo declara, preguntalo; sin prefijo, los
nombres de esquema que no vinieron en las notas quedan pendientes.

Si un campo no trae `schema`, el script lo propone con `schema_name(prefijo, display, tipo)`:

| Tipo de campo | Convención | Ejemplo (prefijo `axx`) |
|---|---|---|
| Texto / moneda / numérico | `{prefijo}_{nombre}` | `axx_account` |
| Option set / Choice | `{prefijo}_{nombre}code` | `axx_accounttypecode` |
| Booleano / Sí-No | `{prefijo}_is{nombre}` | `axx_ispartnerproject` |
| Fecha | `{prefijo}_{nombre}date` | `axx_paymentdate` |
| Lookup | `{prefijo}_{nombre}id` | `axx_contactid` |

Todo en minúsculas, sin acentos ni espacios. Es una **propuesta**: si las notas ya dan el
nombre, va en `schema` y se respeta.

## 8. Requisitos de seguridad — `seguridad`

- `jerarquia_bu`: texto con la jerarquía de unidades de negocio.
- `roles`: lista de `{"nombre", "permisos"}`, con `permisos` = `{"tabla", "crear",
  "leer", "escribir", "eliminar", "asignar", "compartir"}`. Niveles:

  | Nivel | Abreviatura |
  |---|---|
  | Ninguno | `N/A` |
  | Usuario | `U` |
  | Unidad de negocio | `BU` |
  | Unidad principal e hijas | `BU+` |
  | Organización | `O` |

- `equipos_acceso`: lista de `{"nombre", "tabla", "permisos"}` (Access Teams).
- `privilegios_misc`: lista de `{"privilegio", "nivel", "rol"}` (edición masiva, combinar,
  auditoría, etc.).

## 9. Informes (Reportes) — `informes`

Una entrada por informe: `{"nombre", "proposito", "contenido", "filtros", "parametros",
"vista", "mapeo_campos"}`. `contenido` = métricas, KPIs y campos clave; `vista` = tabla,
gráfico o matriz; `mapeo_campos` = lista de `{"dato", "campo"}` (qué campo del modelo
alimenta cada dato).

## 10. Tableros (Dashboards) — `dashboards`

Lista de `{"nombre", "proposito", "contenido", "consumidores", "datos_requeridos",
"reportes"}`, una por tablero.

## 11. Estrategia de almacenamiento de datos — `almacenamiento`

`synapse`, `datalake`, `byod`, `fabric` como `True`/`False`, y `notas` con frecuencia de
actualización, fuentes y volumen estimado si las notas lo cubren.

## 12. Integración — `integraciones`

Una entrada por integración:

- `nombre`
- `alcance`: sistemas origen y destino, tipo de datos, frecuencia, uni o bidireccional.
- `componentes`: conectores, colas, API gateway, ETL, middleware. **En el orden del flujo**,
  como lista o como texto separado por comas o flechas (`A -> B -> C`): de ahí sale el diagrama.
- `formato_datos`: JSON, XML, CSV…
- `mapeo_campos`: lista de `{"origen", "destino", "transformacion"}`.
- `request_response`: ejemplo de request y response, si las notas lo dan (se muestra tal cual).
- `logging`: logging y manejo de errores.

**Diagrama de arquitectura:** el script dibuja un **borrador** Mermaid con los componentes en
el orden listado. Para algo más rico (sistemas en paralelo, colas de error), pasá el código en
`diagrama_mermaid` dentro de la integración. Sin componentes, queda el lugar marcado.

## 13. Migración — `migracion`

`datos` (configuración, maestros, históricos), `fuentes` (origen y formato), `herramientas`
(Data Import, Dataflows, KingswaySoft…), `validaciones` (pre y post), `pruebas`,
`criterios_exito`, `contingencia` y `mapeo_campos` (lista de `{"origen", "destino",
"transformacion"}`).
