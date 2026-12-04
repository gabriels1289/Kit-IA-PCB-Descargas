# Reproducción del reemplazo Graphify — 2026-10-24

La validación anterior había registrado `[WinError 5] Access is denied` al
ejecutar `os.replace` sobre un `graphify-out/graph.json` ya existente en
`.kit-cache/research-install-c913f2cd`. El preflight falló de forma visible y
recomendó leer fuentes directas; no marcó el índice como vigente.

Se creó un producto nuevo bajo `.kit-cache/graphify-repro-20261024`, con el kit
copiado y entornos de CRG/Graphify ya instalados usados sólo para la prueba.
`context.build` creó ambos índices; después se añadió una fuente Markdown y se
repitió `context.build`. Los dos índices quedaron `fresh=true`, y el SHA-256 de
`graphify-out/graph.json` cambió: el reemplazo del archivo existente funcionó.
No hubo cambios en el producto original ni en el índice de la copia anterior.

En la copia que falló, `Get-Acl graph.json` devolvió
`UnauthorizedAccessException`. En la copia nueva, `Get-Acl` pudo leer la ACL y
el archivo se reemplazó. Ambos archivos tenían atributo `Archive`. Esta
evidencia apunta a un permiso particular del archivo anterior, pero no
demuestra cómo adquirió esa ACL. No hay una regresión reproducible del
publicador bajo permisos normales, así que no se cambió `context.py` para
alterar permisos, borrar el archivo ni ocultar el error.

Si vuelve a ocurrir en una instalación nueva, conservar logs y ACL del destino,
registrar el proceso que lo creó y comparar propietario/herencia antes de
decidir una reparación. El fallback a fuentes directas sigue siendo obligatorio
cuando el preflight falla. No se creó commit ni versión nueva.
