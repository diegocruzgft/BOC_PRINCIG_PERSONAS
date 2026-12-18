# Punto técnico: RP Actual Vivienda (VIV_020) - modelado, supuestos, reestimación y preguntas abiertas

## Modelado: tipo de parámetro nuevo `rp_actual_vivienda` (mismo criterio del piloto VIV_018)
**Elegido en el sandbox (Juicio de la fábrica, confianza media):** tipo nuevo con `ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT`, `ADMMPP_PR.VW_VIV_TASAS_RENTAB_POND_ACT`,
`ADMMPP_PR.SP_MERGE_VIV_TASAS_RNTB_PND_CT` (nombres con estándar MPP, ver `CAMBIOS_POR_CAPA_RP_ACTUAL.md`) y su variable `CONFIG_JSON_RP_ACTUAL_VIVIENDA`. No se tocó nada de Libre Inversión.
- Qué respalda Kora: `cwp` de LI tiene las mismas columnas sin Línea (S020-4: Segmento, Rango inferior RP actual, Clúster, Rango clúster, Piso, Techo y las dos ponderaciones); existen `SP_MERGE_TASAS_RENTAB_POND_ACT` y `VW_TASAS_RENTAB_POND_ACT`; cada tipo tiene su entrada de front con un solo conjunto de columnas y su `CONFIG_JSON_<TIPO>`; el cargue reemplaza todo (S020-1).
- Razones: (1) Vivienda agrega **Línea** y la llave cambia de 4 a 5 campos; (2) si compartieran tabla, el reemplazo total de un Excel de Vivienda podría borrar lo de LI (no se sabe si la tabla real distingue producto); (3) aislamiento de lo productivo.
- Lo que contradice o no se puede confirmar: el molde y S020-4 dicen «extender `cwp` a VIVIENDA». Es válido si la tabla real ya tiene producto y se añade Línea, o si «extender» solo significa agregar `products:['VIVIENDA']` y la columna. Sin el DDL real de `TBL/VW/SP_MERGE_TASAS_RENTAB_POND_ACT` no se puede decidir. Cambiar de decisión implica rehacer tabla, SP y configuración (capas separadas), no las validaciones, que son lógica pura.

## Supuestos aplicados (todos pendientes de validar con el negocio, Wilson Moreno)
| Código | Supuesto | Dónde está / cómo apagarlo |
| --- | --- | --- |
| S0 v2 | Mensaje de duplicado oficial para SP nuevos: `El registro que intenta cargar ya existe para la llave Segmento=…, Línea=…, Rango inferior RP actual=…, Clúster=…, Rango clúster=…` (5 campos en orden de la HU) | Lo arma el SP (pasos 10 y 11, CONCAT); el caso de uso solo lo reconoce por el prefijo (`DUP_PREFIX`) |
| S020-1 | Solo cargue Excel, reemplazo total, sin edición manual | No hay endpoints de edición/borrado; `merge(truncate=True)` atómico (transacción del SP) |
| S020-2 | Escala: ordenar por `Rango_inferior_RP_actual` dentro de cada Clúster y Rango_cluster y rechazar repetidos (estrictamente creciente, **por confirmar**) | `config.cwp_flags()`: `escala_estricta` (true) y `escala_agrupar_por` (`["cluster","rango_cluster"]`); solo en el caso de uso (el SP real no la cubre) |
| S020-3 | Ponderación actual + nueva = 100 por fila, tolerancia 0,0001, rechazo con la fila | flags `validar_ponderacion`, `ponderacion_tolerancia`; solo en el caso de uso |
| S020-4 | Objetos de backend corresponden a `CONFIG_JSON_CWP` + Línea | `CONFIG_JSON_RP_ACTUAL_VIVIENDA` (`VALID_COLUMNS`) |
| S020-5 | Rango de -9999999999 a 100 aceptado tal cual (**por confirmar**) | paso 5 del SP (constantes -9999999999 % a 100 %, 4 decimales); **ya no es conmutable** (decisión de la alineación al SP real); columna `DECIMAL(16,6)` en fracción; sin CHECK en la base |
| S020-6 | **No** se valida Piso <= Techo (**por confirmar**) | flag `validar_piso_le_techo` (false); solo en el caso de uso |

Las banderas se cambian con `RP_ACTUAL_FLAGS_JSON='{"escala_estricta": false, "validar_piso_le_techo": true}'` (JSON parcial; ver `.env.example`).
Interpretaciones propias, no inventos de reglas: el Excel y la API usan **puntos porcentuales** (12.5 = 12,5 %; 0.125 = 0,125 %), y el SP los guarda como fracción (patrón real: se quita `%`, coma a punto y se divide entre 100; también acepta coma decimal); la tolerancia 0,0001 está en esas mismas unidades; `-100%` a `100%` de Piso se toma de la tabla de campos; Clúster y Rango_cluster se validan contra sus catálogos pero **no** entre sí (no hay regla en la HU).

## Reestimación del esfuerzo (roadmap: 6 h, subestimadas)
Desglose razonado a partir de lo construido aquí (horas de ingeniería, sin contar acceso al banco ni espera de respuestas del negocio):

| Frente | Horas |
| --- | --- |
| Análisis del código real de `cwp`/LI y decisión nuevo vs extender (hoy no hay código real) | 3 |
| SQL: tabla, vista, SP con 9 columnas, escala, ponderación y 2 catálogos nuevos; auditoría; pruebas en SQL Server | 6 |
| Backend: config, validaciones S020-2 y S020-3 con mensajes por fila, caso de uso, registro | 5 |
| Front: entrada `ParameterDefinition` (9 columnas, 4 filtros, 3 catálogos), prueba de cargue y de grilla | 3 |
| Pruebas: unitarias de cada validación, Excel de prueba, guía manual, regresión | 5 |
| Integración con el ambiente (pipeline, Checkmarx), revisión de código, ajustes tras el negocio (3 puntos por confirmar) | 4 |
| **Total** | **26 h** (rango 22-30 h) |

Esfuerzo ya consumido en el sandbox: construcción y pruebas de las capas SQL (sin ejecutar), backend, snippet de front y documentación. Con el código real a la mano, lo que queda es trasladar y probar contra el ambiente (frentes 1, 2, 4 y 6).
**Es una reestimación de la fábrica, no una cifra aprobada;** se justifica por las dos validaciones nuevas (escala y ponderación) y las dos tablas de catálogo adicionales. Roadmap original: 6 h.

## Preguntas abiertas (para el negocio / el banco)
1. S020-2: ¿la escala debe ser **estrictamente** creciente (rechazar repetidos) o se permiten repetidos?
2. S020-2: el grupo de la escala es literal «Clúster + Rango_cluster» (varios Segmento/Línea comparten escala y no pueden repetir rango inferior). ¿Es así o la escala es por Segmento + Línea + Clúster + Rango_cluster? (`escala_agrupar_por`).
3. S020-5: ¿es correcto el rango de -9999999999% a 100% para el rango inferior?
4. S020-6: ¿se agrega Piso <= Techo?
5. ¿La tolerancia 0,0001 de la ponderación está en puntos porcentuales (como aquí) o en fracción (1 = 100 %)?
6. ¿Cada Rango_cluster pertenece a un Clúster concreto (validar la combinación)? La HU no lo dice.
7. Nombre oficial del tipo (`serviceType`) y si se extiende `cwp` o se crea tipo nuevo (requiere el DDL real).
8. ¿Cuál es el catálogo real de Líneas (VIV_002) en el front?
