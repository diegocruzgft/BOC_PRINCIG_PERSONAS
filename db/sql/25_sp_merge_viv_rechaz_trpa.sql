-- SP por alinear con SP_MERGE_VIV_FACTOR_AJUSTE_FTP (su script NO esta disponible; solo se sigue el patron SP_MERGE_<...>).
-- HU-VIV_020. Nombre: SP_MERGE_VIV_RECHAZ_<PARAM> da 41 caracteres y quitar todas las vocales del plural aun da 32, asi que se
-- usa la sigla TRPA (Tasas Rentab Pond Act) tambien en este SP (excepcion a la regla de vocales, para caber en 30).
-- Registra un cargue rechazado en la auditoria (no toca TBL_VIV_TASAS_RENTAB_POND_ACT). Estructura propuesta. Sin ejecutar.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_MERGE_VIV_RECHAZ_TRPA
    @USUARIO VARCHAR(100), @NOMBRE_ARCHIVO VARCHAR(260) = NULL, @DETALLE NVARCHAR(2000) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    INSERT INTO ADMMPP.TBL_VIV_AUD_TASAS_RNTB_PND_CT (DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_NOMBRE_ARCHIVO, STR_DETALLE)
    VALUES (SYSUTCDATETIME(), @USUARIO, 'RECHAZADO', @NOMBRE_ARCHIVO, LEFT(@DETALLE, 2000));
END;
GO
