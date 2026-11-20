<!--
Plantilla de PR del método Axxon (axxon-metodo). ADO la carga sola al abrir un PR
si está en .azuredevops/pull_request_template.md de la rama por defecto.
Borrá lo que no aplique: una plantilla que se llena en piloto automático no vale nada.
Tope: 4000 caracteres (el conector ADO rechaza más, no corta). Apuntá a ~3.500 y
mandá el detalle largo al mensaje de commit.
-->

## Qué cambia y por qué

<!-- El "por qué" es lo que no se puede leer del diff. Escribí eso. -->

## Alcance / blast radius

<!-- Qué partes del repo toca y quién consume lo que cambia. -->

## Lente de review

<!-- Decile al revisor QUÉ mirar. Sin esto, revisa lo que no es. -->

- [ ] **Código**: corrección, casos borde, manejo de errores
- [ ] **Contrato**: ¿rompe a algún consumidor?
- [ ] **Proceso**: cambia cómo trabajamos, no qué produce el sistema

Nivel de revisión (`/metodo:code-review` lo calcula con `nivel_revision.py`): `docs` / `codigo` / `seguridad` <!-- Dejá el que dio. -->

- `docs`: sólo el CI, sin informe. Si se pidió revisar igual (`/metodo:code-review igual`), el informe va como thread.
- `codigo`: informe de `/metodo:code-review` y pasada de bugs (`/code-review`), en un thread de este PR apenas se abre.
- `seguridad`: lo de `codigo` más `/security-review`, en el mismo thread. <!-- /security-review sólo desde la sesión abierta en la rama del PR (METODO.md §3.5). -->

## Definition of Done

- [ ] El CI está en verde
- [ ] Con nivel `codigo` o `seguridad`: la mutación del ticket se probó (da rojo sin el cambio)
- [ ] Si cambió una regla durable, quedó en el `CLAUDE.md` con su porqué
- [ ] Si quedó algo a medio hacer, está en `TECH-DEBT.md` y no en un comentario suelto
- [ ] Si es una decisión estructural, hay un ADR
- [ ] Si cambia lo que ve un usuario, su doc (README o manual) se actualizó en este mismo PR

## Trabajo relacionado

AB#
