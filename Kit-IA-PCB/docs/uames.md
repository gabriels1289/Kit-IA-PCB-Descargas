# UAMES — memoria y evolución verificable

UAMES complementa la continuidad del kit con experiencias verificables. Funciona
con Python 3.11+ estándar, sin cuentas, red, embeddings, base externa ni llamadas LLM.
La [auditoría previa](development/2026-10-16-uames-audit.md) describe la arquitectura
original. El [cierre de implementación](development/2026-10-16-uames-closeout.md)
contiene inventario, pruebas y límites observados.

## Versionado, clientes y captura rápida

Esta sección manda sobre las descripciones de almacenamiento de más abajo.

- Se versionan `.uames/config.json` y `.uames/records/<id>.json` (registro e historial, un archivo
  por registro): dos ramas que capturan a la vez no generan conflicto. Si ambas editan el mismo
  registro, Git marca ese archivo y UAMES lo nombra hasta que se resuelva.
- Contador, eventos, locks, snapshots y recuperación quedan locales e ignorados. Un
  `.uames/store.json` de la versión anterior se lee y se migra en la próxima escritura.
- La escritura es atómica por archivo; una interrupción durante `restore` se corrige repitiéndolo.
- `note` captura en un paso, `brief` resume (verificado / sin verificar), `hash` calcula el sha256
  de evidencia (estable entre CRLF y LF) y `forget` borra un registro cargado por error.
- `uames_install.py --root .` conecta hooks de Claude Code, Codex, Gemini, Copilot y Cursor, la
  instrucción en AGENTS.md y un aviso `pre-commit`. OpenCode y Windsurf quedan cubiertos por
  AGENTS.md y el aviso de commit. Tras clonar: `uames_install.py --root . --git-hook-only`.
- Se rechazan secretos conocidos, rutas absolutas y correos; no nombres propios ni datos de
  clientes: revisar el diff antes de subirlo.
- Repos sin kit usan la instalación autónoma `.uames-kit/`.

## Arquitectura y almacenamiento

`scripts/uames.py` es el núcleo/CLI. `Memory(root)` separa almacenamiento y operaciones
del runtime. No depende de herramientas PCB. `integrations/uames-record.schema.json`
define registros v1; se valida con un subconjunto explícito de JSON Schema implementado
en Python estándar. No se usa un validador genérico de esquemas arbitrarios.
`integrations/uames-domains.json` proporciona perfiles de revisión para software, PCB
y firmware, no comandos automáticos. Para otro dominio: identificar artefactos, riesgos,
fuentes, validadores y aceptación; agregar un perfil y señales. Los nombres son abiertos.

En cada raíz de kit/producto autorizada se crea, sólo al ejecutar `init`:

```text
.uames/
  config.json          Identidad de proyecto y presupuestos
  records/             Fuente de verdad versionada: un archivo por registro
  local/               Contador y eventos, no versionados
  write.lock           Exclusión de escritores; no se roba automáticamente
  snapshots/           Copias locales explícitas con checksum
```

Seis ámbitos lógicos conviven sin duplicar archivos. Universal sólo admite dominio
`universal`; domain exige un dominio concreto; kit queda ligado a su nombre; project
a la identidad local; agent añade identidad de rol y execution añade ID de tarea.
La recuperación filtra dominio, kit, proyecto, agente y ejecución. Cambiar de ámbito
requiere una nueva formulación y revisión; `amend` no permite ampliar el alcance.
No lee carpetas vecinas ni memoria global del usuario. Para mover un producto,
conservar `.uames` mediante respaldo privado conserva su identidad. No publicarlo.

Tipos de registro: `learning`, `failure`, `success`, `decision`, `knowledge-gap` e
`improvement`. Comparten metadatos de clasificación, autor, condiciones, causa,
corrección propuesta/aplicada, resultado, regla, evidencia, sensibilidad, relaciones
y vigencia. La categoría distingue razonamiento, ejecución, herramientas, integración,
validación, interpretación, entorno e información insuficiente. Una causa desconocida
permanece `unknown`; un éxito aislado no se universaliza.

## Uso desde una raíz inicializada

Sustituir `Kit-IA-PCB` por el kitPath real. En mantenimiento del propio kit, usar
`python scripts/uames.py --root . ...`; no iniciar la carpeta padre como producto.

```powershell
python Kit-IA-PCB/scripts/uames.py --root . init
python Kit-IA-PCB/scripts/uames.py --root . retrieve --domain pcb --signal footprints --log
python Kit-IA-PCB/scripts/uames.py --root . draft --domain pcb --scope project --title "Revisión de pines" --rule "Comparar pines y pads con el datasheet exacto antes de aprobar el footprint." | Set-Content -Encoding utf8 .uames/candidate.json
```

`draft` no escribe. Completar el JSON antes de capturarlo: origen real, problema,
condiciones, resultados, señales y límites. No guardar prompts, razonamientos extensos,
datos personales innecesarios, secretos ni documentos licenciados/confidenciales.
El ejemplo es una propuesta, no un aprendizaje ya demostrado.

```powershell
python Kit-IA-PCB/scripts/uames.py --root . capture --file .uames/candidate.json
python Kit-IA-PCB/scripts/uames.py --root . show --id L_ID
python Kit-IA-PCB/scripts/uames.py --root . amend --id L_ID --revision 1 --file .uames/changes.json --reason "Nueva evidencia"
```

`L_ID` representa el ID devuelto, con formato `L-` y 32 caracteres hexadecimales.
`changes.json` es un objeto con los campos a revisar, no un registro completo. Sólo
se permite revisar candidatos o investigaciones. Identidad, autor, estado, aprobación
y alcance no se reescriben. Las decisiones humanas no se editan: crear propuesta vinculada.

## Evidencia, estados y autoridad

Cada evidencia requiere `source`, `artifact` relativo a la raíz, `sha256`, `validator`,
`result` (`passed`, `failed`, `inconclusive`) y `limitations`. `--evidence-file` acepta
un array de estos objetos. Calcular el hash del artefacto real; conservar versión de
herramienta, condiciones, comando ejecutado y salida dentro del reporte referenciado.
No usar una afirmación del agente como única prueba de su propia conclusión.

```powershell
Get-FileHash docs/verification/reporte.json -Algorithm SHA256
python Kit-IA-PCB/scripts/uames.py --root . transition --id L_ID --state validated --revision 2 --reason "Revisión del reporte y límites" --evidence-file .uames/evidence.json
```

La validación sólo acepta evidencias con resultado satisfactorio y hash vigente. El
agente debe haber revisado previamente su significado técnico: UAMES comprueba estructura
e integridad; no ejecuta el campo validator ni prueba la veracidad de la fuente.
Observación, hipótesis, evidencia y resultado verificado son estados epistemológicos;
`candidate`, `investigating`, `validated`, `approved`, `rejected`, `superseded` y
`deprecated` son estados de gobernanza. Validado no equivale a política aprobada.

Sólo después de autorización humana explícita y concreta:

```powershell
python Kit-IA-PCB/scripts/uames.py --root . transition --id L_ID --state approved --revision 3 --reason "Aceptación del propietario" --actor user --approval "Referencia a la autorización real"
```

El flag `--actor user` es una declaración auditable del operador, no autenticación.
Nunca usarlo para inventar aprobación. Al pasar a investigación se retiran validación
y aprobación previas; hace falta validar/aprobar otra vez. Rechazados y deprecados pueden
reabrirse en investigación con motivo. Superseded es terminal. Las decisiones humanas
requieren además nueva autorización para transiciones, y quedan protegidas al restaurar.

## Recuperación y contexto

Nivel A: reglas universales aplicables; B: registros del contexto actual; C: detalle
con `show --id`. Sólo A/B validados/aprobados vigentes se recuperan. Las señales
estructuradas se comparan con tags/signals; nunca se cruza dominio por similitud textual.
Los registros que declaran señales exigen alguna coincidencia. El orden usa coincidencias,
aprobación y dominio, con desempate estable por ID. No es búsqueda semántica. Cada
resultado conserva las condiciones, límites de evidencia y condiciones de obsolescencia.

`--agent` y `--run` habilitan sus ámbitos correspondientes. `--max-chars` puede reducir
el presupuesto. Configuración predeterminada: 6000 caracteres de contenido seleccionado,
12 registros, 8 MB por store y 500 eventos recientes. No son tokens medidos. El sobre
JSON y la lista de conflictos no se cuentan como contenido seleccionado. El usuario
puede ajustar límites positivos en config.json. El historial no se poda automáticamente;
si llega al límite, se detiene la escritura y se pide conservar respaldo/consolidar.

Las contradicciones declaradas y afirmaciones distintas sobre un mismo `subject` entre
registros aplicables se señalan y se retiran de recomendaciones hasta investigar.
`audit` también informa relaciones ausentes y reclamaciones competidoras. La detección
no comprende contradicciones semánticas con subjects diferentes: requiere revisión humana.

```powershell
python Kit-IA-PCB/scripts/uames.py --root . audit
python Kit-IA-PCB/scripts/uames.py --root . metrics
python Kit-IA-PCB/scripts/uames.py --root . usage --id L_ID --result applied --artifact docs/verification/reporte.json --explanation "Se contrastó la numeración antes de revisar el esquema"
```

`--log` registra IDs recuperados, revisión, caracteres y tiempo, sin guardar consulta ni
prompt. Recuperar no implica usar. `usage` requiere un artefacto y distingue applied,
helped, failed y not_used. Las métricas describen eventos de la ventana conservada;
tokens, beneficio causal, costos y rendimiento del agente quedan desconocidos hasta
contar con instrumentación/casos comparables. No se afirma ahorro ni menos errores reales.

## Integración de agentes y runtimes

La entrada común y el bloque generado AGENTS/CLAUDE/GEMINI ordenan recuperación antes
de tareas relevantes y reflexión con evidencia antes del cierre. Los adaptadores de
Copilot, Cursor, OpenCode y Cascade reciben esa misma entrada. Hooks existentes recuerdan
el procedimiento en eventos compatibles; no extraen aprendizajes ni registran prompts.
Los hijos siguen entry y consultan su agente/dominio. No se crean nuevos roles.

Si el cliente no inyecta el contexto de hooks, la entrada sigue siendo el protocolo
manual. Repetir init del bootstrap después de actualizar el kit regenera los bloques;
usar primero dry-run si hay configuración. No se afirma que una sesión ya abierta
haya cargado las instrucciones nuevas. No se modifica memoria nativa/global de Claude,
Codex ni conectores de esta conversación. Los hooks siguen sin llamar a modelos.

## Vigencia, transferencia y privacidad

Al cambiar un hash o vencer `reviewAfter`, el registro deja de recuperarse. No hay
caducidad universal: definir fecha sólo según volatilidad y condiciones. Cambios de
versiones, normas, APIs, bibliotecas o componentes requieren inspección de sus fuentes;
sin acceso no se presume vigencia. Registrar reemplazo/contradicción y motivo al deprecar.

Export/import es opcional, local y explícito. Sólo exporta título, formulación, dominio,
scope, specialty, tags, signals y subject de un registro público, aprobado y vigente
universal/domain/kit. No exporta evidencia cruda, rutas, proyecto, historial ni aprobación.
`--reviewed` declara que una persona revisó privacidad y aplicabilidad; no ejecutarlo
sin esa revisión. La formulación debe generalizarse antes de aprobar/exportar; no hay
un redactor automático capaz de garantizar anonimización.

```powershell
python Kit-IA-PCB/scripts/uames.py --root . export --id L_ID --reviewed | Set-Content -Encoding utf8 .uames/transfer.json
python Kit-IA-PCB/scripts/uames.py --root . import --file .uames/transfer.json --reviewed
```

En otra raíz autorizada, copiar el bundle revisado explícitamente a su `.uames` antes
de importar. Entra como candidato privado sin evidencia ni autoridad heredada. El checksum
detecta alteraciones accidentales, no autentica al emisor. No hay sincronización/red.

`.uames` está excluido de Git, corpus de grafos y ZIP del kit, incluso anidado en docs.
El exportador usa una lista de archivos permitidos. Los paquetes de fabricación toman
sólo artefactos del candidato existente; UAMES no añade contenido al candidato.
El detector de secretos rechaza patrones conocidos y campos sensibles; no garantiza
detectar toda información personal/confidencial. La revisión de contenido es necesaria.
Gitignore no elimina archivos ya versionados: inspeccionar `git ls-files` antes de
compartir y retirar cualquier memoria que alguien haya incorporado manualmente.
No hay cifrado ni ACL nuevas: se mantienen los permisos del entorno local.

## Evolución, reversión y mantenimiento

Una mejora requiere `proposal`: problem, evidence, change, benefit, risks, cost,
validation, approvalRequired y level. Nivel 0 observa, 1 aprende, 2 optimiza dentro de
permisos, 3 altera conducta compartida, 4 afecta controles críticos. Los niveles 3/4
exigen aprobación humana. El backlog no aplica patches; preparar una modificación
reversible, probar regresiones y usar el flujo habitual de mantenimiento/autorización.
Una regla aprobada no autoriza compras, publicaciones, cambios de permisos ni hardware.

```powershell
python Kit-IA-PCB/scripts/uames.py --root . snapshot --name antes-de-revision
python Kit-IA-PCB/scripts/uames.py --root . restore --name antes-de-revision --revision REVISION_DEL_STORE --reason "Revertir curación revisada"
```

`audit` muestra la revisión del store; `show` muestra la revisión del registro. Restore
exige la primera, verifica checksum/identidad, preserva las versiones reemplazadas en
historial e incrementa revisiones para impedir que un escritor viejo sobrescriba cambios.
Rechaza restauraciones que alteren decisiones humanas existentes. Respaldos siguen
siendo privados; copiar `.uames` fuera de la máquina requiere autorización apropiada.

Escritor exclusivo por O_EXCL, revisión optimista y replace atómico; lectores ven un
snapshot completo. Un lock tras caída no se roba por tiempo. Primero comprobar PID,
procesos y ausencia de escritores, conservar copia, y sólo entonces retirar el lock
manualmente dentro de la raíz. Los temporales incompletos no son fuente de verdad.
No se promete recuperación de daño físico del disco ni pérdida de energía durante fsync
del sistema. Ante JSON corrupto: no editar ni sobrescribir a ciegas; respaldar el archivo
dañado y recuperar una copia local íntegra revisada. Restore normal exige store legible
para proteger decisiones e historial. Si está corrupto, `recover --name SNAPSHOT
--damaged-sha256 HASH --approval REFERENCIA_REAL` exige autorización humana expresa para
recuperación de desastre: parar escritores primero, validar identidad/checksum/esquema
del snapshot y conservar todos los bytes dañados codificados en hexadecimal en
`.uames/recovery`. Verifica el hash exacto del archivo dañado bajo lock antes de cambiarlo.
Esta operación puede perder del estado activo decisiones posteriores al snapshot: hay
que conciliarlas desde la copia conservada y reiniciar agentes. No ejecutar ese comando
por iniciativa de un aprendizaje ni inferir autorización a partir del flag. Rechaza
stores legibles: en ese caso usar restore normal, que protege decisiones humanas.

Esquema inicial v1: no hay datos heredados que migrar. Las versiones desconocidas se
rechazan; una migración futura deberá conservar backup, probar ida/vuelta y no degradar
aprobaciones. Curación bajo demanda: audit, leer casos afectados, revisar equivalencia,
enlazar relacionados/reemplazos, validar y deprecar con motivo. No borrar historial
ni consolidar automáticamente reglas cuya equivalencia no se haya comprobado.

## Evaluación y límites

`python -m unittest discover -s tests -v` prueba persistencia entre procesos, selección,
deduplicación, aislamiento, secretos conocidos, decisiones humanas, contradicciones,
obsolescencia por hash/fecha, CAS, concurrencia real, interrupción antes de replace,
snapshot/restore, transferencia y ausencia de herramientas. Las pruebas escriben sólo
bajo `.kit-cache`. Se conservan además las pruebas de instalación/contexto/fabricación.

Son pruebas del mecanismo y escenarios sintéticos. Pendiente: sesiones autenticadas
por cliente, eficacia longitudinal con agentes, evaluación ciega antes/después y
validación física/electrónica. No hay clasificación semántica automática, extracción
de experiencias por LLM, red, búsqueda de cambios de normas/componentes ni verificación
de identidad humana. Esas limitaciones son explícitas; el agente aporta la revisión
semántica proporcional siguiendo rules/memory.md.
