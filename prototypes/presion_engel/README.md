# Pruebas de presión Engel → DAQ (TEMPORAL)

Herramienta **provisional y no oficial** para diagnosticar por qué la presión de
la Engel (salida analógica, 0 / 5 mV/bar) llega al DAQ más baja de lo que muestra
su panel. No forma parte de la aplicación de monitorización: no importa ni
modifica nada de ella ni de `config/`. Se puede borrar esta carpeta cuando se
acabe el diagnóstico.

- Abrir: doble clic en `abrir_pruebas.bat`, o
  `py -3.11 prototypes/presion_engel/pruebas_presion.py`
- Sin DAQ (para probar la interfaz): añadir `--sim`.
- **Cerrad antes la aplicación de monitorización**: el puerto COM del DAQ solo
  lo puede usar un programa a la vez.

Una pantalla por prueba, en el mismo orden que el documento impreso
`Guia_pruebas_presion_Engel_DAQ.docx`: Preparación, Prueba 1 (tensión a lo
largo del camino), Prueba 2 (masas), Prueba 3 (intercambiar salidas en la
Engel), Prueba 4 (contactos / borne 5) y Resumen.

Lee los 8 bornes a ±10 V más la palabra digital (el driver la necesita para
alinear el flujo). Conversión igual que la aplicación:
`valor = inicial + mV / resolución`. Lo anotado se guarda automáticamente en
`data/diagnostics/presion_engel_<fecha>.json` (carpeta ignorada por Git).
