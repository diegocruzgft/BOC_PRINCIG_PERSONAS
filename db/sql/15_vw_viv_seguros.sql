-- Vista de la grilla de VIV_023 y del catalogo para VIV_024 (catalog_father) en el esquema de programas ADMMPP_PR: SELECT simple de
-- las columnas fisicas, SIN TOP y SIN ORDER BY. El repositorio ordena, pagina y, si el caso de uso lo pide, filtra BLN_ESTADO = 1
-- para el catalogo (S023-3 por confirmar); la grilla muestra todos. Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP_PR.VW_VIV_SEGUROS AS
SELECT NUM_ID_SEGURO, STR_DESCRIPCION, BLN_ESTADO, STR_DESCRIPCION_LLAVE, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION
FROM ADMMPP.TBL_VIV_SEGUROS;
GO
