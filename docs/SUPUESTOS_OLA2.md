# Supuestos y preguntas abiertas - Ola 2 (SF-216, rama `feature/SF-216-171226-ola2`)

Fuente: Kora, nodo `par_metros_pricing_personas_historias_de`, slot `supuestos_triage_sf216` y la sección «Supuestos aplicados
(triage SF-216)» de cada `hu_viv_0xx`. **Todos están pendientes de validar con el negocio (Wilson Moreno)**; se construyó con
ellos y cada uno queda trazado en el código (los casos de uso y repositorios de `backend/`, comentarios `S0xx`) y aquí. Si el negocio rechaza uno,
se ajusta en el spec del parámetro y se regenera el SQL y el snippet (`tools/`).

## Supuestos comunes a toda la Ola 2
| ID | Supuesto | Dónde está |
| --- | --- | --- |
| S0 | Mensaje de duplicado (corrección SF-216): SP nuevos (019, 021, 022) formato S0 v2 `El registro que intenta cargar ya existe para la llave <Campo>=<valor>, ...` (CONCAT, primer duplicado, igual en archivo y contra la tabla). SP reales sin modificar: VIV_014 `...para el producto <producto>`; VIV_015 S0 v2; VIV_016 mensajes fijos (archivo / tabla) | `sp_spec.py`, SQL generado, pruebas |
| Ola 2-A | Cada cargue exitoso **reemplaza todo** el parámetro de Vivienda; duplicados validados **solo dentro del archivo** | `replace_all` (adaptadores), `SP_MERGE_*` |
| Ola 2-B | Porcentajes como **decimal (fracción) con 4 decimales**: `0.125` = 12,5 %. Se acepta la celda numérica `0.125` (así guarda Excel un 12,5 %), el texto `0.125` y el texto `12.5%`. Un número sin `%` fuera del rango se **rechaza** (no se reinterpreta como puntos). Decimales sobrantes: se **rechazan** (única excepción, VIV_019: se **redondean** porque su HU dice «redondeo a 4 decimales») | `parse_pct` (`domain.py`), `PCT_MAX_DECIMALS` |
| Ola 2-C | VIV_021 (Cumplimiento_RO, va con la RO) y VIV_022 (Ajuste_Cumplimiento_RO) son **parámetros distintos** | entidades, repositorios y casos de uso distintos |
| Ola 2-D (decisión de diseño) | Igual que el piloto VIV_018: **cada HU es un tipo de parámetro nuevo** con su tabla, vista y SP, porque sus columnas difieren de las de Libre Inversión. Pendiente de confirmar por las personas (ver `PUNTO_TECNICO_OLA2.md`) | un `ParamSpec` por HU |
| Ola 2-E | Nombres de columna del Excel **tal cual la HU** (guion bajo, «Línea» con tilde; comparación sensible a mayúsculas, tras recortar espacios y normalizar Unicode); celda vacía = valor ausente; catálogos sin distinguir mayúsculas, se guarda la escritura del catálogo | `config.valid_columns`, `validate_file` |
| Ola 2-F | Booleano (Subrogación): se acepta `Sí`, `Si`, `No` (sin distinguir mayúsculas ni tildes) y los booleanos de Excel; se muestra `Sí`/`No` | `parse_bool` |
| Heredados del piloto | Texto de filtros «contiene» sin distinguir mayúsculas; numéricos y Sí/No por igualdad; hora en UTC (`AAAA-MM-DDThh:mm:ssZ`); usuario por cabecera `X-Usuario`; auditoría propia (estructura propuesta); sin Blob para archivos grandes; sin validar solapamiento de rangos | ver `CAMBIOS_POR_CAPA.md` (D9 a D18) |

## Preguntas abiertas (no se inventó respuesta: se construyó con la opción configurable y se dejó trazada)
| ID | Pregunta | HU | Cómo quedó |
|---|---|---|---|
| Q-O2-1 | Los porcentajes ¿se guardan y cargan como fracción (0.125) o como puntos (12.5) como el piloto VIV_018 (`OPEX_EA` de 0 a 100)? El supuesto de la petición («decimal con 4 decimales») y S016-3 / S015-2 («decimal de 0 a 1») se aplicaron como **fracción**; el piloto se dejó **tal cual** (puntos) | todas | `FRAC` frente a `parse_pct_points` en los casos de uso de cargue |
| Q-O2-2 | Encabezado «Cluster» (sin tilde, VIV_022) frente a «Clúster» (con tilde, VIV_021): se usó el de cada HU tal cual. ¿Deben ser iguales? | 022, 021 | `CONFIG_JSON_<TIPO>` permite cambiarlo sin código |

## VIV_016 CoR por PI Vivienda
| ID | Supuesto aplicado | Dónde |
|---|---|---|
| S0 / S016-1 | VIV_016 ya existe en el banco: se refleja su SP real (mensaje fijo por Segmento, Línea, Rango monto, Rango PI, Subrogación y Estado garantía; contra la tabla `Uno o más registros ya existen para la llave funcional definida.`) | réplica `29_...` |
| S016-2 | La etiqueta «1NA» del sprint no afecta la construcción | — |
| S016-3 | `Rango_PI_inferior` y `COR_PI_EA` con 4 decimales, decimal de 0 a 1 | `kind='pct'`, rango 0 a 1 |
| CA5 | Orden: Segmento, Línea, Monto (numérico), PI (numérico), Subrogación (Sí→No), Estado garantía (Nuevo→Usada; se ordena alfabéticamente, que coincide con Nuevo antes de Usada) | `ParamSpec.sort`; SQL `SUBROGACION DESC` |
| CA7 | No hay edición ni borrado manual: solo Excel | sin endpoints de edición (prueba) |
| Filtros | «Filtros por todos los campos de la llave»: texto «contiene»; monto, PI y Sí/No por igualdad (PI acepta `0.05` o `5%`) | `GetParamsUseCase` |
| Construcción | «Extender `corpi` de LI a VIVIENDA, con Excel y solo lectura»: aquí tipo nuevo `cor_pi_vivienda` (decisión de diseño, ver `PUNTO_TECNICO_OLA2.md`) | — |

Preguntas abiertas VIV_016: **Q-O2-1** (fracción frente a puntos). **Q-016-1**: el orden «de Nuevo a Usada» ¿es alfabético o el del catálogo ESTADO_GARANTÍA (VIV_005)? Hoy coinciden con los datos ficticios.

## VIV_015 CoR por Score Vivienda
| ID | Supuesto aplicado | Dónde |
|---|---|---|
| S0 | VIV_015 ya existe en el banco: S0 v2 con las etiquetas del SP real (Segmento, Línea, Plazo, Monto, Score, Subrogación, Estado) | réplica `28_...` |
| S015-1 | Orden de la **tabla de ordenamiento**: Segmento, Línea, Rango_monto_inferior, Rango_score_inferior, Subrogación (Sí→No), Estado_garantía (Nuevo→Usada); Rango_plazo_inferior como último criterio; se descarta el orden de CA4 | `ParamSpec.sort`; SQL `ORDER BY` |
| S015-2 | `COR_Score_EA` es tasa efectiva anual, decimal de 0 a 1 (0 % a 100 %) con 4 decimales | `kind='pct'` |
| S015-3 | Sin validación de coherencia ni solapamiento de rangos; solo la llave única (como `cor` de LI) | prueba `test_s015_3_...` |
| CA5 | Valida estructura, nombres de columna y columnas duplicadas; ignora columnas adicionales | `validate_file` |
| Rangos | `Rango_plazo_inferior` y `Rango_score_inferior`: entero de 0 a 1000; `Rango_monto_inferior`: entero ≥ 0. El plazo **no** se valida contra PRODUCTO_PLAZOS (la HU solo da el rango 0-1000) | `Col.lo/hi` |
| Filtros | CA3 lista Segmento, Línea, Score, Subrogación, Estado_garantía, Monto y Plazo = los 7 campos de la llave | `filter=True` |
| Construcción | «Extender `cor` a VIVIENDA, con Excel y solo consulta»: aquí tipo nuevo `cor_score_vivienda` | — |

Preguntas abiertas VIV_015: **Q-O2-1** (fracción o puntos). **Q-015-1**: la inconsistencia CA4 / tabla de ordenamiento se resolvió con S015-1; falta que el negocio la confirme. **Q-015-2**: ¿el plazo debe validarse contra producto/plazos (VIV_012) como en VIV_018/019?

## VIV_019 Otros ingresos y egresos
| ID | Supuesto aplicado | Dónde |
|---|---|---|
| S0 | S0 v2 con Segmento, Línea, Rango plazo inferior, Rango monto inferior | `sp_spec.py` |
| S019-1 | El cargue hace **reemplazo total** del parámetro de Vivienda (se descarta «por producto»: el archivo no trae campo Producto) | `replace_all`, SP |
| S019-2 | Duplicados validados **solo dentro del archivo** (no «contra lo ya cargado», porque el archivo reemplaza todo) | prueba `test_s019_2_...` |
| S019-3 | El valor se guarda con su signo tal como viene (-100 % a 100 %, 4 decimales); si es ingreso o egreso lo interpreta el cálculo | `kind='pct'`, rango -1..1 |
| Redondeo | Esta HU dice «redondeo a 4 decimales»: se **redondea** (mitad hacia arriba, antes de validar el rango) en lugar de rechazar los decimales sobrantes como en las demás HU | `Col.round4=True` |
| Plazo | `Rango_plazo_inferior`: «Producto/plazos (VIV_012)»; se valida contra `PRODUCTO_PLAZOS` del producto `PRODUCTO_VIVIENDA` (por defecto `VIVIENDA`), igual que el piloto VIV_018 | `HomeLoanParamColumn.plazo_de_producto` |
| Orden y filtros | Segmento y Línea alfabético; Plazo y Monto numérico; todo ascendente; filtros por los 4 campos | `ParamSpec.sort` |
| Construcción | «Extender `oie` de LI a VIVIENDA, con Excel y solo lectura»: aquí tipo nuevo `otros_ing_egr_vivienda` | — |

Preguntas abiertas VIV_019: **Q-O2-1** (fracción o puntos). **Q-019-1**: el redondeo (esta HU) frente al rechazo (las demás): ¿se unifica? **Q-019-2**: el SP revalida el rango pero recibe el valor ya redondeado por el caso de uso; si el banco quiere redondear en SQL hay que añadirlo al SP.

## VIV_021 RO Vivienda
| ID | Supuesto aplicado | Dónde |
|---|---|---|
| S0 | S0 v2 con los 9 campos de la llave | `sp_spec.py` |
| S021-1 | **Cumplimiento_RO (esta HU) y Ajuste_Cumplimiento_RO (VIV_022) son parámetros distintos.** Cumplimiento_RO viaja junto con la RO (como `ctp` de LI); el ajuste es VIV_022 (como `actp`) | `TargetProfitabilityHomeLoan` sin columna de ajuste; prueba `test_s021_1_...` |
| S021-2 | **Reemplazo total** del parámetro de Vivienda en cada cargue (se descarta «por producto»: no hay campo Producto) | `replace_all`, SP |
| S021-3 | Sin validación de coherencia entre rangos; solo la llave única (como LI) | prueba `test_s021_3_...` |
| Tipos | Score y plazo: entero de 0 a 1000; monto: entero ≥ 0 (el plazo no se valida contra PRODUCTO_PLAZOS: la HU solo da 0-1000); Rentabilidad_objetivo y Cumplimiento_RO: -100 % a 100 %, decimal con 4 decimales | `Col` |
| Orden | Segmento, Línea, Destino, Tipo tasa (alfabético); Score, Monto, Plazo (numérico); Clúster, Rango_clúster (alfabético); todo ascendente | `ParamSpec.sort` |
| Filtros (CA4) | Solo Segmento, Línea, Destino, Tipo tasa, Clúster y Rango clúster (los numéricos no son filtro en esta HU) | `filter=True` |
| CA6 | La grilla solo muestra el último cargue; no hay opción de actualizar registros | sin endpoints de edición |

Preguntas abiertas VIV_021: **Q-O2-1** (fracción o puntos), **Q-O2-2** (encabezado «Clúster» con tilde en esta HU y «Cluster» sin tilde en VIV_022). **Q-021-1**: la HU dice «queda solo el último cargue de cada producto incluido en el archivo» pero no hay campo Producto: se resolvió con S021-2 (reemplazo total); falta confirmarlo. **Q-021-2**: los datos de `SP_OBTENER_RENTAB_OBJ` (consulta de la RO por el cálculo) no se tocaron: ¿quién la consume en Vivienda?

## VIV_014 Factor Ajuste FTP
| ID | Supuesto aplicado | Dónde |
|---|---|---|
| S0 / S014-1 | VIV_014 ya existe en el banco: SP real sin modificar, mensaje `El registro que intenta cargar ya existe para el producto <producto>` | réplica `27_...` |
| S014-2 | La edición manual solo **actualiza** registros existentes; no se crean ni eliminan registros a mano. Solo se edita el valor `Factor Ajuste FTP`; la llave (Producto, Tipo Tasa, Plazo) identifica el registro y no se edita | `ParamSpec.editable`, `UpdateParamUseCase`, `PUT update-param` |
| S014-3 | Un nuevo cargue Excel reemplaza toda la información, **incluidas las ediciones manuales**; la auditoría conserva el historial (cargues y ediciones con valor anterior y nuevo) | `replace_all`, auditoría `EDICION` |
| CA1 | La «última actualización exitosa» incluye las ediciones manuales (usuario, fecha y hora de la última, sea cargue o edición) | `get_last_load` |
| CA6 | «Mismas validaciones y trazabilidad» en la edición: mismo rango (-100 % a 100 %), 4 decimales, auditoría con usuario y hora | `UpdateParamUseCase` |
| Plazo | «Producto/plazos (VIV_012)»: el **par** (producto, plazo) debe existir en PRODUCTO_PLAZOS (un plazo válido para un producto puede no serlo para otro). Los plazos que se muestran en la edición no se pueden cambiar (llave) | `Col.plazo_con` |
| Producto | Catálogo PRODUCTOS (TO_096); datos ficticios `VIVIENDA`, `PRODUCTO_FICTICIO_A/B`. Producto, tipo tasa por contiene sin distinguir mayúsculas; plazo por igualdad | — |
| Orden | Producto asc, Tipo Tasa asc, Plazo numérico asc | `ParamSpec.sort` |
| Construcción | Parámetro nuevo (`viewType 'table'`, `supportsFileUpload true`, `editButton true`; molde `ftp`) | snippet |

Preguntas abiertas VIV_014: **Q-O2-1** (fracción o puntos). **Q-014-1**: ¿el administrador puede editar también la llave (Producto, Tipo Tasa, Plazo) o solo el factor? Se asumió solo el factor (editar la llave equivale a crear o mover registros, lo que S014-2 descarta). **Q-014-2**: CA2 pide el literal «…ya existe para el producto XXX»: se aplicó S0 (con la llave completa); falta confirmar con el negocio. **Q-014-3**: ¿cuál es el rol que puede editar? (sin autenticación en el sandbox; el real depende de APIM, gap T2). **Q-014-4**: la edición manual no verifica que haya habido un cargue previo; solo exige que el registro exista.

## Supuestos de la alineación al SP real (SF-216)
- Nombres de columnas de las vistas de VIV_015/016 (estilo camelCase de VIV_014: strSegmento, strLinea, numRangoPlazoInferior, ..., numCostoRiesgoEa, numCostoRiesgoPiEa) y esquema `ADMMPP`: no están en la referencia.
- Columna de porcentaje de la vista de VIV_014: `numFactorAjusteFtp`; propiedades JSON de los SP reales de 015/016: PascalCase por analogía.
- Columnas id de `TBL_TIPO_TASA_GEN` (`NUM_ID_TIPO_TASA`), `TBL_VIV_ESTADOS_GARANTIAS` (`NUM_ID_ESTADO_GARANTIA`, `STR_DESCRIPCION`) y la de enlace de `TBL_PRODUCTO_PLAZOS` (`NUM_ID_PRODUCTO`).
- Mensajes de pasos distintos al duplicado en los SP reales de 015/016: los del patrón. Nombres de llave única y PK de las réplicas.
- Los porcentajes del Excel en fracción (0.125) viajan como `12.5%` porque el SP divide entre 100; los booleanos viajan como true/false o el texto original.
- El SP acepta coma decimal (`0,5`), antes rechazada por el caso de uso; el SP real de VIV_014 no limita decimales.
