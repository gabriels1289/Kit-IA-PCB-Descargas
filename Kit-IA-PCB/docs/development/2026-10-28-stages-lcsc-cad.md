# Etapas, LCSC, EasyEDA y relación kit-proyecto

## Implementado

- `rules/stages.md` y `scripts/stages.py` (`status`, `approve`, `reopen`): cinco etapas
  con validación explícita; sólo la simulación puede omitirse, con motivo. El script no
  puede comprobar que una persona aprobó, igual que `authorizedBy` en el proveedor.
- Plantilla `docs/design/COMPONENTS.md` con ciclo de vida, reemplazo, LCSC, fuente y fecha.
- Reglas de disposición de placa y presentación HTML (`docs/presentation/index.html`).
- Columna LCSC en `bom.csv` del candidato; ejemplo de `bomMapping`/`positionMapping`.
- `cad: "kicad"` en `.pcb-kit/project.json` (solo valor admitido hoy).
- Pruebas: orden de etapas, aprobación explícita, omisión de simulación, reapertura y
  presencia del campo LCSC. 62 pruebas de `tests/test_kit.py` pasan.

## Decisiones

- **EasyEDA no se incorpora.** No se probó en la práctica: la búsqueda no halló MCP ni
  exportación sin interfaz gráfica oficiales; los MCP comunitarios necesitan el editor
  abierto y una extensión manual. Las garantías del kit (`pcb.py check`, hashes,
  `pcb_edit.py`) dependen de `kicad-cli`. El beneficio del catálogo LCSC se obtiene con
  el campo LCSC. Reabrir sólo si un MCP demuestra una tarea completa con exactitud.
- **Se mantiene 1 kit : 1 proyecto.** Configuración de clientes, preflight, índices,
  UAMES, bloqueos y copias viven en el producto; compartirlos exige aislar proyectos y
  fijar versiones. Alternativa pendiente: un comando de sincronización que sólo planifique.

## Límites

- Las reglas nuevas no se ensayaron con un agente en una sesión instalada.
- El ciclo de vida y el stock los verifica el agente con fuentes públicas; no hay
  integración automática con LCSC.
- El README y su edición HTML no se actualizaron; se hará al preparar versión.
