-- Vista de la grilla de VIV_023 y del catalogo para VIV_024 (catalog_father: el adaptador filtra ESTADO = 'Activo' para
-- crear nuevas categorias, S023-3 por confirmar; la grilla muestra todos). Sin ejecutar.
CREATE OR ALTER VIEW ADMMPP.VW_SEGUROS_VIVIENDA AS
SELECT ID_SEGURO AS ID, DESCRIPCION, ESTADO, USUARIO_ACTUALIZACION, FECHA_ACTUALIZACION FROM ADMMPP.TBL_SEGUROS_VIVIENDA;
GO
