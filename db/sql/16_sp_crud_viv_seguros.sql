-- ADMMPP_PR.SP_CRUD_VIV_SEGUROS (VIV_023): SP de tabla ADMINISTRABLE nueva (CRUD en pantalla, sin cargue de archivo). NO es un SP de
-- cargue, asi que NO sigue los 14 pasos de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (sin @items_json, #src ni @truncate: la HU no tiene cargue).
-- Sigue el patron documentado de SP_CRUD_VIV_USOS_VIVIENDA: nombre SP_CRUD_VIV_<TABLA>, el SP valida la unicidad y emite el mensaje
-- "El <entidad> <descripcion> ya existe." (aqui: "El seguro <descripcion> ya existe."). Su script NO esta disponible: firma, forma de
-- salida (fila unica ok/message o THROW) y auditoria reales son DESCONOCIDAS; aqui: @ACCION C/U, THROW con el texto, auditoria en la
-- misma transaccion. Sin ejecutar.
-- @ACCION: C = crear, U = editar (incluye inactivar con @ESTADO). No hay 'D': sin borrado fisico (S023-2). @LLAVE = llave de
-- unicidad (sin mayusculas ni espacios, S023-4) que calcula el caso de uso porque la regla es configurable (DUP_IGNORE_ALL_SPACES);
-- el SP la guarda y la hace cumplir (UQ_VIV_SEGUROS_LLAVE). Inactivar NO toca ninguna tabla hija: los Tipo Seguro de VIV_024 se
-- conservan (S023-3, por confirmar). Lo que el SP NO cubre y decide el caso de uso: obligatoriedad, largo y Estado valido.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_CRUD_VIV_SEGUROS
    @ACCION CHAR(1), @ID INT = NULL, @DESCRIPCION VARCHAR(60) = NULL, @LLAVE VARCHAR(60) = NULL, @ESTADO BIT = NULL, @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @antes NVARCHAR(MAX), @despues NVARCHAR(MAX), @msg_duplicado NVARCHAR(2048);
    SET @msg_duplicado = CONCAT(N'El seguro ', LTRIM(RTRIM(@DESCRIPCION)), N' ya existe.');   -- S0 de tablas CRUD: "El <entidad> <descripcion> ya existe."
    BEGIN TRY
        IF @ACCION = 'D' THROW 50020, 'ERR_SIN_BORRADO', 1;
        IF @ACCION NOT IN ('C', 'U') THROW 50014, 'ERR_ACCION_INVALIDA', 1;
        BEGIN TRAN;
        IF @ACCION = 'C'
        BEGIN
            IF EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_SEGUROS WITH (UPDLOCK, HOLDLOCK) WHERE STR_DESCRIPCION_LLAVE = @LLAVE) THROW 50011, @msg_duplicado, 1;
            INSERT INTO ADMMPP.TBL_VIV_SEGUROS (STR_DESCRIPCION, BLN_ESTADO, STR_DESCRIPCION_LLAVE, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION)
            VALUES (LTRIM(RTRIM(@DESCRIPCION)), @ESTADO, @LLAVE, @USUARIO, @ahora);
            SET @ID = SCOPE_IDENTITY();
            SET @despues = (SELECT NUM_ID_SEGURO AS id, STR_DESCRIPCION AS descripcion, CASE BLN_ESTADO WHEN 1 THEN 'Activo' ELSE 'Inactivo' END AS estado
                            FROM ADMMPP_PR.VW_VIV_SEGUROS WHERE NUM_ID_SEGURO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            INSERT INTO ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_OPERACION, NUM_ID_REGISTRO, LOB_VALOR_NUEVO)
            VALUES ('seguros_vivienda', @ahora, @USUARIO, 'CREAR', @ID, @despues);
        END
        ELSE
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_SEGUROS WITH (UPDLOCK) WHERE NUM_ID_SEGURO = @ID) THROW 50012, 'ERR_NO_ENCONTRADO', 1;
            IF EXISTS (SELECT 1 FROM ADMMPP.TBL_VIV_SEGUROS WITH (UPDLOCK, HOLDLOCK) WHERE STR_DESCRIPCION_LLAVE = @LLAVE AND NUM_ID_SEGURO <> @ID) THROW 50011, @msg_duplicado, 1;
            SET @antes = (SELECT NUM_ID_SEGURO AS id, STR_DESCRIPCION AS descripcion, CASE BLN_ESTADO WHEN 1 THEN 'Activo' ELSE 'Inactivo' END AS estado
                          FROM ADMMPP_PR.VW_VIV_SEGUROS WHERE NUM_ID_SEGURO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            UPDATE ADMMPP.TBL_VIV_SEGUROS
               SET STR_DESCRIPCION = LTRIM(RTRIM(@DESCRIPCION)), BLN_ESTADO = @ESTADO, STR_DESCRIPCION_LLAVE = @LLAVE,
                   STR_USUARIO_ACTUALIZACION = @USUARIO, DTM_FECHA_ACTUALIZACION = @ahora
             WHERE NUM_ID_SEGURO = @ID;
            SET @despues = (SELECT NUM_ID_SEGURO AS id, STR_DESCRIPCION AS descripcion, CASE BLN_ESTADO WHEN 1 THEN 'Activo' ELSE 'Inactivo' END AS estado
                            FROM ADMMPP_PR.VW_VIV_SEGUROS WHERE NUM_ID_SEGURO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            INSERT INTO ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_OPERACION, NUM_ID_REGISTRO, LOB_VALOR_ANTERIOR, LOB_VALOR_NUEVO)
            VALUES ('seguros_vivienda', @ahora, @USUARIO, 'EDITAR', @ID, @antes, @despues);
        END
        COMMIT;
        SELECT NUM_ID_SEGURO, STR_DESCRIPCION, BLN_ESTADO, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION FROM ADMMPP_PR.VW_VIV_SEGUROS WHERE NUM_ID_SEGURO = @ID;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK;
        THROW;
    END CATCH
END;
GO
