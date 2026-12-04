@echo off
setlocal
REM Copia esta carpeta dentro de TU proyecto y hace doble clic.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar.ps1" -ProjectRoot "%~dp0.." -InstallSystem -Git -OfferEditor
if errorlevel 1 (
  echo La preparacion o la aplicacion termino con un error. Conserva el mensaje anterior.
  echo Abri README.html y busca 'Si algo no sale como esperabas' para seguir.
) else (
  echo Para seguir despues, abri la carpeta del producto con tu aplicacion y pedi 'Retoma el proyecto'.
  echo En VS Code, usa el panel de tu extension. Consulta README.html para los pasos.
)
pause
