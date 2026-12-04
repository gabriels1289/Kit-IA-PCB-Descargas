# Auditoría UAMES — 2026-10-16

Auditoría de solo lectura previa a implementar. Fuente: README, entry, architecture,
bootstrap, adapters, hooks, journal, common, export_kit, tests y roles locales.

## Capacidades observadas

- Kit 1.3.1; Python ejecutado 3.14.3 (contrato 3.11+). Codex CLI 0.142.0 y
  Claude Code 2.1.296 presentes en PATH; Gemini no encontrado. Esto no prueba sesiones.
- Coordinador y cinco roles de producto; mantenimiento con mantenedor y revisor.
  Un escritor, hasta dos hijos y profundidad uno. Sin necesidad de agentes nuevos.
- Requisitos, decisiones con autor, handoff e historial de sesiones ya persistentes.
  Hooks refrescan grafos y recuerdan cierre; no interpretan resultados ni aprenden.
- CRG 2.3.6, Graphify 0.8.47 y MCP KiCad 0.20.1 fijados; instalación local y
  smoke disponibles. Grafos son índices derivados, no memoria semántica ni autoridad.
- Entradas y adaptadores de siete familias; fallback manual para interfaces sin hooks.
- Escritura temporal y replace, confinamiento por resolve, manifiestos/backups de
  instalación, test_kit y exportador ZIP existentes. Git local; no se creó commit.
- Sin registro de aprendizajes, estados, evidencia por hash, recuperación por ámbito,
  control concurrente de memoria, transferencia ni medición de uso de conocimiento.
- No se inspeccionaron memorias globales, proyectos vecinos, credenciales ni cuentas.
  Los MCP de esta conversación no demuestran conexión de los clientes del producto.

## Documentación oficial consultada

- [Codex AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md):
  instrucciones de proyecto como punto de entrada. UAMES usará referencia explícita.
- [Claude memory](https://code.claude.com/docs/en/memory) y
  [subagents](https://code.claude.com/docs/en/sub-agents): memoria nativa e instrucciones
  tienen alcances propios. No sobrescribirlas ni presumir que son compartidas.

Las páginas oficiales se consultaron el 2026-10-16. No se agregan eventos nativos ni
campos de configuración nuevos: se reutiliza el contrato de hooks ya implementado.

## Decisión de implementación

Núcleo Python estándar, almacenamiento JSON local privado fuera de los grafos,
esquema versionado, snapshot atómico con historial y revisión optimista bajo lock.
Una fuente de verdad; índice y métricas derivados. Seis ámbitos lógicos filtrados
sin acceder a otras raíces. Registros tipados para aprendizajes, fallos, éxitos,
decisiones, lagunas y mejoras. Recuperación A/B acotada, C por ID explícito.
Validación de artefactos locales por hash; perfiles de dominio describen qué significa
la evidencia. El núcleo no ejecuta comandos almacenados ni certifica un diseño.

Integración mínima en entrada, instrucciones generadas y recordatorio del hook.
Captura semántica por agente al reflexionar; no extracción automática del prompt.
Transferencia local explícita de conocimiento aprobado público, reingresa candidato.
Propuestas estructurales quedan en backlog hasta autorización y validación habitual.

## Riesgos y mitigaciones

Memoria falsa: candidato por defecto, evidencia y validación separadas de aprobación.
Filtración: exclusión completa de .uames de grafos/ZIP/Git, sin sincronización.
Concurrencia: lock exclusivo sin robo automático, CAS y reemplazo atómico.
Contexto excesivo: presupuesto de caracteres y selección por ámbito/dominio/señales.
Obsolescencia: revisión explícita y hashes; no caducidad universal inventada.
Compatibilidad: pruebas del kit y ejecuciones independientes en .kit-cache.

No se requiere una dependencia nueva, embeddings, servidor, LLM, hook adicional ni
modificación de políticas críticas. El pedido autoriza esta ampliación local reversible.
