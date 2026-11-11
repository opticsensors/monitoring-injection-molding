# Retomar la investigación de la celda

Actualizado: **2026-11-05**, incorporando un simulador 3D solicitado para estudiar elevación, inclinación y ondulaciones. Se conservan los requisitos y el estudio de calibración del 2026-11-04. La celda no está construida; no hay ensayos físicos ni equipos comprados confirmados.

**Revisión comercial y corrección de presupuesto 2026-11-11:** el usuario rechaza gastar unos 700 € en luz y pide opciones Amazon de **30–60 €**. Se sustituye la recomendación inicial del panel VA por una **mesa de luz A3 económica** para el prototipo: TOHETO A3 con cable ~36 € o ARTDOT A3 ~24 €; HUION L4S A4 ~40 € como alternativa con área activa documentada. Importes de comparador, no precio final Amazon verificado; [fuentes, ASIN y prueba pendiente](../hardware/research/deep_dive_2026-11-04/lighting_candidates.md). Se mantienen SBS-LW-1030 a 178 € con IVA, FLIR BFS-U3-200S6M-C a 645,50 € sin IVA y Computar V3522-MPZ a 476 € sin IVA. Con 21 % sobre cámara/lente, luz de 30–60 € y reserva de 40–60 € para conexión de báscula, subtotal orientativo **1.605–1.655 €** antes de estructura, apoyo, calibración, cable de cámara, alimentación adicional y envíos que falten. No hay compra ni ensayo físico; carga de báscula y prestaciones siguen por verificar.

**Nuevo:** [simulador 3D y modelo Python](../hardware/research/spiral_simulator/README.md), [abrir visor](../hardware/research/spiral_simulator/simulador.html). Visor CAD mínimo con centro interior fijo por defecto al variar desnivel; añade caída radial con planta XY conservada y corrige el desplazamiento del centro en el bulto. Mantiene referencias alternativas de altura, curvas sin estirar, focal/altura/FOV y separación de perspectiva/proyección. El nuevo icono «Errores simulados» abre un panel junto a Parámetros: sesgo de escala y distorsión radial sintética, ambos a cero inicialmente. «Error L» incluye geometría y los errores añadidos; «Error Ø» muestra el mayor error local de un ancho horizontal ideal ajustable, no el diámetro físico completo. La distorsión es un supuesto configurable, no una calibración de la lente real. Los ejemplos muestran que el error de subir toda la pieza 1 mm no representa un alabeo de 1 mm. No cambia la especificación física de P-08 ni demuestra prestaciones del equipo.

**Realismo de los errores simulados (2026-11-05):** [revisión y escenarios](../hardware/research/spiral_simulator/README.md#realismo-y-magnitudes-de-ensayo-revisión-web-del-2026-11-05). El modelo radial de un coeficiente es válido como sensibilidad, pero no identifica el Computar. Sus fichas indican 0,0 % nominal; ±1–5 % no se presentan como valores esperados. No hay un error de escala típico atribuible a la FLIR: depende de referencia, altura, ajustes y deriva. Se documentan ejemplos de fabricante y barridos hipotéticos pequeños, sin modificar la interfaz ni atribuirles probabilidades o garantías.

## Lectura de entrada

**Comparativa solicitada con opciones del PPT, 2026-11-11:** reincorporados B.K.Licht 293 × 293 mm (27 € históricos) y OSRAM 300 × 300 mm (69 € históricos), sin precio actual Amazon confirmado. Reconsultadas KERN FKB 8K0.1 + KUP-03 (~526 € con 21 %, antes de envío) y Adam CKT 8H (~654 € con IVA), ambas fuera del presupuesto de báscula. PCE-BSK 1100 conectado: escenario actualizado **235,71 €** al subir el adaptador a 34,90 € netos. Detalles en [básculas](../hardware/components/scales_shortlist.md) y [paneles](../hardware/research/deep_dive_2026-11-04/lighting_candidates.md). Cámara y lente recomendadas se mantienen en FLIR mono y Computar 35 mm.

**Auditoría numérica del visor (2026-11-05):** [método y alcance](../hardware/research/spiral_simulator/README.md#auditoría-independiente-de-cálculo--2026-11-05), [resultados](../hardware/research/spiral_simulator/audit_results.json). Datos del sensor BFS-U3-200S6M-C recontrastados con FLIR; 52 configuraciones mediante OpenCV y homografía inversa, 7 curvas por integración continua y 16 comparaciones Python/JavaScript. Incluye composición de escala/distorsión y proyección de segmentos transversales; prueba del panel nuevo y restauración a cero en navegador. Paso refinado a 0,01 mm. El cálculo geométrico es consistente; Ø sigue siendo un ancho horizontal ideal, no el error completo de una sección física. FOV/muestreo de lente delgada no sustituyen la calibración del objetivo real; distinguir los 35 mm iniciales del visor de los 75 mm de la oferta.

1. [Requisitos vigentes](requirements.md) y [definición de medidas](measurement_definition.md).
2. **[Dictamen de viabilidad y prototipo recomendado](../hardware/research/deep_dive_2026-11-04/feasibility.md).**
3. **[Calibración dimensional: píxeles→mm](../hardware/research/calibration_2026-11-04/README.md)**: literatura en inglés, FLIR/Computar, alternativas al checkerboard y protocolo de validación.
4. [Investigación ampliada](../hardware/research/deep_dive_2026-11-04/README.md): artículos, Reddit, óptica, pesaje, soporte y cálculos con sus límites.
5. [Básculas comparadas](../hardware/components/scales_shortlist.md) y [primeras pruebas con medios disponibles](../validation/protocols/first_lab_checks.md).
6. [PowerPoint con imágenes](presentation_summary.md) y [geometría original](geometry_reference.md), cuando se necesite la propuesta histórica.

## Respuestas recibidas: no volver a preguntarlas

- **Interesan ambas cosas:** avance de llenado y cambios pequeños/contracción en espirales completas. Son resultados distintos; no imponer la geometría nominal a la pieza observada.
- **0,1 mm es una orientación**, no un límite obligatorio común de longitud y diámetro. Importa distinguir variación de piezas del ruido.
- La colada debe conservarse idealmente en fotos. Se admite estudiar un soporte transparente, incluso ranurado; no hay diseño aprobado.
- Pieza con colada: estimación del usuario de **100 g o menos**. Soporte + luz: unos **2 kg estimados**. Ninguno está pesado.
- Pesaje: **0,01 g deseado; 0,1 g mínimo y justo**. Máximo **300 € con IVA y conexión al PC**.
- FLIR + Computar son recomendaciones de STEMMER, abiertas a alternativas y no compradas.
- **2 m no es aceptable; 1 m ya es alto pero se puede considerar.** Distinguir distancia óptica y altura total desde mesa.
- Se mide **recién desmoldeada**. La prioridad es hardware; estudiar calor/apoyo sin bloquearse por tiempos de software.
- Hay **pie de rey y básculas de laboratorio sin USB ni RS-232**. El usuario desconoce sus modelos y pide continuar buscando sin depender de ellos. Usarlas para comprobaciones manuales; no volver a proponer descubrir RS-232.
- **PP inicialmente y otros materiales futuros.** No asumir sección circular, opacidad ni una receta universal.

## Conclusión provisional que debe conservarse

La arquitectura 2D + backlight + báscula es razonable. La automatización está respaldada por manuales de modelos concretos; la precisión del conjunto no está demostrada. **Una sola proyección no recupera en general la longitud espacial de una espiral libre alabeada.** Ancho, frente y longitud necesitan ensayos/definiciones separados. La [variación detectable](../hardware/research/deep_dive_2026-11-04/detectable_variation.md) distingue sesgos constantes de cambios de altura; el [estudio de referencias](../hardware/research/deep_dive_2026-11-04/calibration_references.md) evita dar por exacta una cuadrícula nominal.

La focal de **35 mm** es más compatible con la altura preferida: aproximadamente 0,635–0,835 m para campo cuadrado útil 150–200 mm con FLIR, frente a 1,36–1,79 m con 75 mm. Son distancias de lente delgada, no cotas de fabricación. Se han añadido alternativas VA de 35 mm; no elegir por etiqueta de megapíxeles.

El apoyo puede dominar el error: ranura ceñida, presión o colada oculta pueden alterar lo medido. Probar apoyo plano/alivio local y localización holgada; conservar observación de la forma. Columna/brazo y carga de báscula requieren rutas mecánicas distintas. La base 300 × 300 del PPT sigue sin validarse.

**Pesaje:** comparar U.S. Solid USS-DBS28-50 de 5 kg con Steinberg SBS-LW-1030 de 3 kg si el conjunto pesa unos 2 kg. U.S. Solid muestra unos 105–119 € sin total España confirmado; manual específico da repetibilidad ±0,03 g, no ±0,01 g. Steinberg: 178 € con IVA observado, unos 218–238 € con reserva de conexión, sin repetibilidad separada publicada. PCE-BSK 1100 queda para plataforma ligera; escenario 233,29 € conectado, capacidad 1,1 kg. Consultar tablas antes de repetir precios como ofertas.

**Luz:** priorizar **30–60 €** y panel A3 de calco por corrección del usuario del 2026-11-11. El EFFILUX/Edmund de 1,9 kg y 765 € sin IVA queda como referencia histórica; no es compra recomendada. Validar estabilidad de imagen y fuerzas del cable con el panel económico. TPL/VA siguen como posibles préstamos comparativos, sin solicitud realizada.

**Calibración:** obtener un mapa validado del plano real de medida; checkerboard opcional, referencia dimensional necesaria. El estudio específico archiva 17 PDFs y 26 entradas de lectura, distingue intrínsecos/pose/escala y propone validación independiente. No aceptar RMS pequeño como precisión garantizada. Una ráfaga inmóvil puede ocultar sesgos subpíxel; comprobar posición, altura, luz, recolocación y deriva. La propuesta sigue sin ensayo físico.

## Qué evidencia falta ahora

1. Masa real de 3–5 piezas; fotos cenital/lateral/parte inferior de la unión de colada; altura de colada y sección ancho/espesor. Las fotos oblicuas del PPT ya se revisaron.
2. Repetición con pieza fría y apoyo provisional usando calibre/báscula disponibles; después evolución recién desmoldeada, separada del ensayo de repetibilidad.
3. Ensayo óptico con muestras, alturas conocidas y referencia independiente; pesaje con incrementos sobre precarga real.
4. Confirmaciones comerciales/técnicas de modelos concretos: [consultas preparadas, no enviadas](../hardware/research/deep_dive_2026-11-04/supplier_questions.md).

La revisión en SolidWorks quedó pendiente al detenerse el control del ordenador con Escape. No se han extraído nuevas cotas del CAD ni confirmado la sección. No reiniciar automatización del ordenador por inferencia de estas notas.

## Evidencia y mantenimiento

- [Índice estructurado de afirmaciones y fuentes](../hardware/research/deep_dive_2026-11-04/evidence_index.json): alcance, discrepancias y prueba pendiente.
- [Índice de evidencia de calibración](../hardware/research/calibration_2026-11-04/evidence_index.json), [lecturas en inglés](../hardware/research/calibration_2026-11-04/literature_review.md) y [PDFs con hashes](../hardware/research/calibration_2026-11-04/sources/download_manifest.json).
- [Fichas y manuales](../hardware/components/datasheets/README.md), [originales y hashes](references/source_manifest.json), [primeras descargas web](references/research_2026-11-04_manifest.json) y [descargas ampliadas](../hardware/research/deep_dive_2026-11-04/sources/download_manifest.json).
- [Cálculo óptico](../hardware/research/optics_tradeoffs.py) y [sensibilidad geométrica](../hardware/research/deep_dive_2026-11-04/calculation_notes.md): reproducibles, no ensayos físicos.
- [Decisiones](decisions.md) distingue acuerdos y recomendaciones. [Preguntas pendientes](open_questions.md) mantiene lo no resuelto.

No se ha implementado software de inspección ni modificado el contrato de medidas de la aplicación existente.
