-- PROPUESTA de SP NUEVO (no existe en la BD real, que solo tiene SP_MERGE_VIV_FACTOR_AJUSTE_FTP) para la edicion manual de UN registro
-- existente de VIV_014 (CA6, S014-2: solo actualiza el valor; no crea ni elimina). La llave identifica el registro y no se modifica.
-- Queda en la auditoria compartida del sandbox con valor anterior y nuevo (S014-3). No modifica ningun SP existente. Sin ejecutar.
-- Nombre SP_CRUD_VIV_*: familia SP_CRUD_* del backend real (edicion); aqui solo actualiza. Propiedades JSON PascalCase como el SP de cargue.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_CRUD_VIV_FACTOR_AJUSTE_FTP
    @JSON    NVARCHAR(MAX),     -- {"CLAVE": {"Producto": .., "TipoTasa": .., "Plazo": ..}, "CAMBIOS": {"FactorAjusteFtp": ..}}
    @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @detalle NVARCHAR(2000), @anterior DECIMAL(9,6),
        @id_producto INT, @id_tipo INT, @plazo INT,
        @nuevo DECIMAL(18,12) = TRY_CONVERT(DECIMAL(18,12), JSON_VALUE(@JSON, '$.CAMBIOS.FactorAjusteFtp'));
    BEGIN TRY
        IF @JSON IS NULL OR ISJSON(@JSON) <> 1 THROW 50001, 'El contenido no es un JSON valido.', 1;
        IF @nuevo IS NULL OR @nuevo < -1 OR @nuevo > 1 THROW 50003, 'El factor de ajuste FTP debe estar entre -100% y 100%.', 1;
        SELECT @id_producto = p.NUM_ID_PRODUCTO FROM ADMMPP.TBL_PRODUCTOS p
         WHERE UPPER(LTRIM(RTRIM(p.STR_DESCRIPCION))) = UPPER(LTRIM(RTRIM(JSON_VALUE(@JSON, '$.CLAVE.Producto'))));
        SELECT @id_tipo = g.NUM_ID_TIPO_TASA FROM ADMMPP.TBL_TIPO_TASA_GEN g
         WHERE UPPER(LTRIM(RTRIM(g.STR_DSCRP_TIPO))) = UPPER(LTRIM(RTRIM(JSON_VALUE(@JSON, '$.CLAVE.TipoTasa'))));
        SET @plazo = TRY_CONVERT(INT, JSON_VALUE(@JSON, '$.CLAVE.Plazo'));
        BEGIN TRANSACTION;
            SELECT @anterior = NUM_FACTOR_AJUSTE_FTP FROM ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP
             WHERE NUM_ID_PRODUCTO = @id_producto AND NUM_ID_TIPO_TASA = @id_tipo AND NUM_PLAZO = @plazo;
            IF @anterior IS NULL THROW 50020, 'El registro no existe: no se crean registros a mano.', 1;
            SET @detalle = CONCAT('factor_ajuste_ftp: ', CONVERT(VARCHAR(20), CAST(@anterior AS FLOAT)), ' -> ', CONVERT(VARCHAR(20), CAST(@nuevo AS FLOAT)));
            UPDATE ADMMPP.TBL_VIV_FACTOR_AJUSTE_FTP SET NUM_FACTOR_AJUSTE_FTP = @nuevo
             WHERE NUM_ID_PRODUCTO = @id_producto AND NUM_ID_TIPO_TASA = @id_tipo AND NUM_PLAZO = @plazo;
            INSERT INTO ADMMPP.TBL_VIV_AUDITORIA_CARGUES (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_RESULTADO, STR_DETALLE)
            VALUES ('factor_ajuste_ftp_vivienda', @ahora, @USUARIO, 'EDICION', @detalle);
        COMMIT TRANSACTION;
        SELECT @ahora AS DTM_FECHA_ACTUALIZACION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
