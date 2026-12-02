# COPIA GENERADA — no editar acá. Original: axxon-dataverse-agent/scripts/backlog_local.py.
# Regenerar con axxon-dataverse-agent/scripts/sync_referencias.py
"""backlog_local.py — el backlog local del proyecto (FEAT-001, T-1, AB#45961).

En Fase 0 y Fase 1 el backlog (Épicas, candidatas e Historias reales) puede vivir en archivos del
proyecto del cliente mientras no se trabaja contra su ADO. Este módulo es la única pieza que lo
lee, lo valida, lo escribe y regenera su vista; el contrato está en `references/ado-contract.md`
§10 del plugin (original en `docs/ado-contract.md` de axxon-dataverse-agent).

    .d365-backlog/backlog.json   la verdad (se edita, normalmente a través del agente)
    .d365-backlog/backlog.md     la vista, regenerada desde el JSON (no se edita)

Original: `axxon-dataverse-agent/scripts/backlog_local.py`. Las skills que lo usan llevan una copia
generada por `scripts/sync_referencias.py`; si cambia algo, se cambia acá y se regenera.

Uso:
    python backlog_local.py --validar [ruta]   valida el JSON; exit 1 con la lista de errores
    python backlog_local.py --vista [ruta]     valida y regenera la vista .md al lado del JSON
    python backlog_local.py --hash ID [ruta]   imprime el hash de contenido de un ítem
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION_ESQUEMA = 1
RUTA_POR_DEFECTO = Path(".d365-backlog") / "backlog.json"

ESTADOS = ("borrador", "reemplazada", "publicada")
ESTADOS_EPICA = ("borrador", "publicada")  # «reemplazada» es solo de candidatas
TIPOS_HISTORIA = ("candidata", "real")
FIT_GAP = ("fully-covered", "partially-covered", "not-covered")
PROCESOS = ("agile", "scrum", "basic", "cmmi")
RE_EPICA = re.compile(r"^EP-\d{2,}$")
RE_HISTORIA = re.compile(r"^US-\d{2,}$")

# Campos de control: no forman parte del contenido (no entran en el hash).
CAMPOS_CONTROL = ("estado", "ado_id", "hash_publicado")

AVISO_VISTA = ("<!-- Vista generada desde backlog.json con backlog_local.py --vista. "
               "No se edita: se edita el JSON. -->")


class ErrorBacklog(Exception):
    """El backlog local no se puede leer (archivo inexistente o JSON inválido)."""


# ---------------------------------------------------------------------------
# Leer y escribir
# ---------------------------------------------------------------------------

def vacio(proyecto: str = "", proceso: str | None = None) -> dict:
    return {"version": VERSION_ESQUEMA, "proyecto": proyecto, "proceso": proceso,
            "epicas": [], "historias": []}


def cargar(ruta: str | Path = RUTA_POR_DEFECTO) -> dict:
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorBacklog(f"no existe el backlog local '{ruta}'")
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ErrorBacklog(f"'{ruta}' no es JSON válido: {e}") from e


def guardar(backlog: dict, ruta: str | Path = RUTA_POR_DEFECTO, *, con_vista: bool = True) -> list[str]:
    """Valida y guarda. No guarda si hay errores: los devuelve. Con `con_vista`, regenera la vista."""
    errores = validar(backlog)
    if errores:
        return errores
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(backlog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    if con_vista:
        ruta_vista(ruta).write_text(vista(backlog), encoding="utf-8", newline="\n")
    return []


def ruta_vista(ruta_json: str | Path) -> Path:
    return Path(ruta_json).with_suffix(".md")


# ---------------------------------------------------------------------------
# Validar
# ---------------------------------------------------------------------------

def _texto_ok(valor) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def _lista_textos(valor) -> bool:
    return isinstance(valor, list) and bool(valor) and all(_texto_ok(v) for v in valor)


def _es_id_ado(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def _validar_control(item: dict, donde: str, estados: tuple[str, ...] = ESTADOS) -> list[str]:
    errores = []
    estado = item.get("estado", "borrador")
    if estado not in estados:
        errores.append(f"{donde}: estado '{estado}' no válido (válidos: {', '.join(estados)}).")
    ado_id = item.get("ado_id")
    if estado == "publicada" and not _es_id_ado(ado_id):
        errores.append(f"{donde}: está publicada pero no tiene ado_id.")
    if ado_id is not None and estado != "publicada":
        errores.append(f"{donde}: tiene ado_id {ado_id} pero su estado es '{estado}', no 'publicada'.")
    if estado == "publicada" and not _texto_ok(item.get("hash_publicado")):
        errores.append(f"{donde}: está publicada pero no tiene hash_publicado.")
    return errores


def _validar_criterio(c, donde: str) -> list[str]:
    if not isinstance(c, dict):
        return [f"{donde}: cada criterio es un objeto con dado, cuando y entonces."]
    faltan = [k for k in ("dado", "cuando", "entonces") if not _lista_textos(c.get(k))]
    if faltan:
        return [f"{donde}: le falta {', '.join(faltan)} (lista de pasos no vacía)."]
    return []


def validar(backlog: dict) -> list[str]:
    """Devuelve la lista de errores (vacía si el backlog es válido)."""
    if not isinstance(backlog, dict):
        return ["el backlog tiene que ser un objeto JSON."]
    errores = []
    if backlog.get("version") != VERSION_ESQUEMA:
        errores.append(f"version {backlog.get('version')!r} no soportada (se espera {VERSION_ESQUEMA}).")
    proceso = backlog.get("proceso")
    if proceso is not None and str(proceso).lower() not in PROCESOS:
        errores.append(f"proceso '{proceso}' no válido (válidos: Agile, Scrum, Basic, CMMI).")
    epicas = backlog.get("epicas")
    historias = backlog.get("historias")
    if not isinstance(epicas, list) or not isinstance(historias, list):
        return errores + ["'epicas' e 'historias' tienen que ser listas."]

    ids_epica: set[str] = set()
    for i, ep in enumerate(epicas, 1):
        donde = f"Épica #{i} ({ep.get('id', 'sin id') if isinstance(ep, dict) else '?'})"
        if not isinstance(ep, dict):
            errores.append(f"{donde}: tiene que ser un objeto."); continue
        eid = ep.get("id")
        if not isinstance(eid, str) or not RE_EPICA.match(eid):
            errores.append(f"{donde}: id con formato EP-NN.")
        elif eid in ids_epica:
            errores.append(f"{donde}: id repetido.")
        else:
            ids_epica.add(eid)
        if not _texto_ok(ep.get("titulo")):
            errores.append(f"{donde}: falta el título.")
        peso = ep.get("peso_fase0")
        if peso is not None and not (isinstance(peso, (int, float)) and not isinstance(peso, bool) and peso >= 0):
            errores.append(f"{donde}: peso_fase0 tiene que ser un número ≥ 0.")
        errores += _validar_control(ep, donde, ESTADOS_EPICA)

    ids_historia: set[str] = set()
    for i, h in enumerate(historias, 1):
        donde = f"Historia #{i} ({h.get('id', 'sin id') if isinstance(h, dict) else '?'})"
        if not isinstance(h, dict):
            errores.append(f"{donde}: tiene que ser un objeto."); continue
        hid = h.get("id")
        if not isinstance(hid, str) or not RE_HISTORIA.match(hid):
            errores.append(f"{donde}: id con formato US-NN.")
        elif hid in ids_historia:
            errores.append(f"{donde}: id repetido.")
        else:
            ids_historia.add(hid)
        if h.get("epica") not in ids_epica:
            errores.append(f"{donde}: la Épica '{h.get('epica')}' no existe en el backlog.")
        if h.get("tipo") not in TIPOS_HISTORIA:
            errores.append(f"{donde}: tipo '{h.get('tipo')}' no válido (candidata o real).")
        if not _texto_ok(h.get("titulo")):
            errores.append(f"{donde}: falta el título.")
        fg = h.get("fit_gap")
        if fg is not None and fg not in FIT_GAP:
            errores.append(f"{donde}: fit_gap '{fg}' no válido (válidos: {', '.join(FIT_GAP)}).")
        esf = h.get("esfuerzo")
        if esf is not None and not (isinstance(esf, (int, float)) and not isinstance(esf, bool) and esf >= 0):
            errores.append(f"{donde}: esfuerzo tiene que ser un número ≥ 0.")
        for k in ("procode_candidato", "us_tecnica"):
            if k in h and not isinstance(h[k], bool):
                errores.append(f"{donde}: {k} tiene que ser true o false.")
        for k in ("tareas",):
            if k in h and not (isinstance(h[k], list) and all(_texto_ok(t) for t in h[k])):
                errores.append(f"{donde}: {k} tiene que ser una lista de textos.")
        criterios = h.get("criterios", [])
        if not isinstance(criterios, list):
            errores.append(f"{donde}: criterios tiene que ser una lista.")
        else:
            for j, c in enumerate(criterios, 1):
                errores += _validar_criterio(c, f"{donde}, criterio {j}")
        errores += _validar_control(h, donde)

    tipos = {h.get("id"): h.get("tipo") for h in historias if isinstance(h, dict)}
    for i, h in enumerate(historias, 1):
        if not isinstance(h, dict) or "reemplaza" not in h:
            continue
        donde = f"Historia #{i} ({h.get('id')})"
        reemplaza = h["reemplaza"]
        if not (isinstance(reemplaza, list) and all(isinstance(r, str) for r in reemplaza)):
            errores.append(f"{donde}: reemplaza tiene que ser una lista de ids (ej. [\"US-01\"]).")
            continue
        for r in reemplaza:
            if r not in ids_historia:
                errores.append(f"{donde}: reemplaza a '{r}', que no existe.")
            elif tipos.get(r) != "candidata":
                errores.append(f"{donde}: reemplaza a '{r}', que no es una candidata.")
    return errores


# ---------------------------------------------------------------------------
# Hash de contenido (solo lectura después de publicar)
# ---------------------------------------------------------------------------

def hash_item(item: dict) -> str:
    """Hash del contenido del ítem, sin los campos de control. Estable ante el orden de las claves."""
    contenido = {k: v for k, v in item.items() if k not in CAMPOS_CONTROL}
    canon = json.dumps(contenido, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def cambiado_desde_publicacion(item: dict) -> bool:
    """True si el ítem está publicado y su contenido cambió después: ADO manda, no se sobrescribe."""
    return item.get("estado") == "publicada" and item.get("hash_publicado") != hash_item(item)


def tag_backlog(item_id: str) -> str:
    """El tag que lleva en ADO un ítem publicado desde el backlog local: `backlog-us-07` (§3: minúscula)."""
    return f"backlog-{item_id.lower()}"


def buscar(backlog: dict, item_id: str) -> dict | None:
    for item in backlog.get("epicas", []) + backlog.get("historias", []):
        if isinstance(item, dict) and item.get("id") == item_id:
            return item
    return None


# ---------------------------------------------------------------------------
# Fuente del backlog (decisión 3 de FEAT-001)
# ---------------------------------------------------------------------------

def ado_desde_proyecto(ruta: str | Path = ".d365-project.md") -> tuple[str | None, str | None]:
    """Organización y Project de `## Azure DevOps` de `.d365-project.md` (pueden faltar en Fase 0/1)."""
    p = Path(ruta)
    if not p.exists():
        return None, None
    m = re.search(r"## Azure DevOps.*?\n(.*?)(?=\n## |\Z)", p.read_text(encoding="utf-8"), re.DOTALL)
    if not m:
        return None, None
    def campo(nombre: str) -> str | None:
        v = re.search(rf"^[ \t]*-[ \t]*{nombre}:[ \t]*(.*)$", m.group(1), re.MULTILINE)
        valor = v.group(1).strip() if v else ""
        return valor if valor and not valor.startswith("{") else None
    return campo("Organización"), campo("Project")


def fuente_backlog(organizacion: str | None, proyecto: str | None, mcp_responde: bool) -> tuple[str, str]:
    """`("ado" | "local", motivo)`. ADO solo si hay organización y proyecto **y** el MCP responde.

    No depende de que `.d365-project.md` esté completo (recién lo está en el handoff Fase 1 → 2):
    alcanzan organización y proyecto, indicados al invocar la skill o en esas dos líneas.
    """
    if not (organizacion and proyecto):
        return "local", "no hay organización y proyecto de ADO del proyecto"
    if not mcp_responde:
        return "local", "el MCP de Azure DevOps no responde"
    return "ado", f"ADO del proyecto disponible ({organizacion} / {proyecto})"


# ---------------------------------------------------------------------------
# Vista .md
# ---------------------------------------------------------------------------

def texto_criterio(c: dict) -> list[str]:
    """Un criterio en bloque Dado / Cuando / Entonces, con «Y» para los pasos extra."""
    lineas = []
    if c.get("titulo"):
        lineas.append(f"**{c['titulo']}**")
    for clave, palabra in (("dado", "Dado"), ("cuando", "Cuando"), ("entonces", "Entonces")):
        for n, paso in enumerate(c.get(clave, [])):
            lineas.append(f"{palabra if n == 0 else 'Y'} {paso}")
    return lineas


def _estado_txt(item: dict) -> str:
    if item.get("estado") == "publicada":
        extra = " · cambiado en local después de publicar" if cambiado_desde_publicacion(item) else ""
        return f"publicada (AB#{item.get('ado_id')}){extra}"
    return item.get("estado", "borrador")


def vista(backlog: dict) -> str:
    """Markdown determinista: mismo JSON, mismo texto."""
    out = [AVISO_VISTA, "", f"# Backlog — {backlog.get('proyecto') or '(sin nombre de proyecto)'}", ""]
    if backlog.get("proceso"):
        out += [f"Proceso de ADO: {backlog['proceso']}", ""]
    historias = [h for h in backlog.get("historias", []) if isinstance(h, dict)]
    for ep in backlog.get("epicas", []):
        out.append(f"## {ep.get('id')} — {ep.get('titulo')}")
        meta = [f"Estado: {_estado_txt(ep)}"]
        if ep.get("proceso_bpc"):
            meta.append(f"BPC: {ep['proceso_bpc']}")
        if ep.get("enfoque"):
            meta.append(f"Enfoque: {ep['enfoque']}")
        if ep.get("peso_fase0") is not None:
            meta.append(f"Peso Fase 0: {ep['peso_fase0']}")
        out += [" · ".join(meta), ""]
        for h in (h for h in historias if h.get("epica") == ep.get("id")):
            out.append(f"### {h.get('id')} — {h.get('titulo')}")
            meta = [f"Tipo: {h.get('tipo')}", f"Estado: {_estado_txt(h)}"]
            for clave, rotulo in (("fit_gap", "Fit/gap"), ("esfuerzo", "Esfuerzo"), ("gap_id", "GAP")):
                if h.get(clave) is not None:
                    meta.append(f"{rotulo}: {h[clave]}")
            if h.get("procode_candidato"):
                meta.append("pro-code candidato")
            if h.get("us_tecnica"):
                meta.append("US técnica")
            if h.get("reemplaza"):
                meta.append("Reemplaza: " + ", ".join(h["reemplaza"]))
            out += [" · ".join(meta), ""]
            if h.get("como") or h.get("quiero") or h.get("para"):
                out += [f"Como {h.get('como', '…')}, quiero {h.get('quiero', '…')} para {h.get('para', '…')}.", ""]
            if h.get("descripcion"):
                out += [h["descripcion"], ""]
            if h.get("tareas"):
                out.append("**Tareas**")
                out += [f"- {t}" for t in h["tareas"]] + [""]
            if h.get("criterios"):
                out.append("**Criterios de aceptación**")
                out.append("")
                for c in h["criterios"]:
                    out += ["```gherkin", *texto_criterio(c), "```", ""]
            if h.get("consideraciones_d365"):
                out += ["**Consideraciones D365**", "", h["consideraciones_d365"], ""]
    huerfanas = [h for h in historias if h.get("epica") not in {e.get("id") for e in backlog.get("epicas", [])}]
    if huerfanas:
        out += ["## Sin Épica", ""] + [f"- {h.get('id')} — {h.get('titulo')}" for h in huerfanas] + [""]
    return "\n".join(out).rstrip("\n") + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validar", action="store_true", help="valida el backlog local")
    g.add_argument("--vista", action="store_true", help="valida y regenera la vista .md")
    g.add_argument("--hash", metavar="ID", help="imprime el hash de contenido de un ítem")
    ap.add_argument("ruta", nargs="?", default=str(RUTA_POR_DEFECTO))
    args = ap.parse_args(argv)
    try:
        backlog = cargar(args.ruta)
    except ErrorBacklog as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    errores = validar(backlog)
    if errores:
        print(f"El backlog local tiene {len(errores)} problema(s):")
        for e in errores:
            print(f"  - {e}")
        return 1
    if args.hash:
        item = buscar(backlog, args.hash)
        if item is None:
            print(f"ERROR: no hay un ítem '{args.hash}'.", file=sys.stderr)
            return 1
        print(hash_item(item))
        return 0
    if args.vista:
        ruta_vista(args.ruta).write_text(vista(backlog), encoding="utf-8", newline="\n")
        print(f"Vista regenerada: {ruta_vista(args.ruta)}")
        return 0
    n_ep, n_h = len(backlog["epicas"]), len(backlog["historias"])
    print(f"Backlog local válido: {n_ep} Épica(s), {n_h} Historia(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
