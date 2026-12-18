-- ADMMPP_PR.SP_CRUD_ESTAMENTOS (TO_100): SP de tabla ADMINISTRABLE (CRUD en pantalla, sin cargue de archivo). NO es un SP de cargue,
-- asi que NO sigue los 14 pasos de SP_MERGE_VIV_FACTOR_AJUSTE_FTP (no hay @items_json, ni #src, ni @truncate: la HU no tiene cargue).
-- Sigue el patron documentado de las tablas administrables SP_CRUD_VIV_* (p. ej. SP_CRUD_VIV_USOS_VIVIENDA): nombre SP_CRUD_<TABLA>,
-- el SP valida la unicidad y lanza el mensaje de duplicado. Su script NO esta disponible: firma, forma de salida y auditoria reales
-- son DESCONOCIDAS (aqui: @ACCION C/U/D, THROW con el texto, auditoria en la misma transaccion). Sin ejecutar.
-- Mensaje de duplicado: se CONSERVA el texto literal de la HU TO_100 (no el S0 v2). Lo arma el SP y el repositorio lo propaga.
-- @ACCION: C = crear, U = editar, D = eliminar. @LLAVE = llave de unicidad (sin mayusculas ni espacios) que calcula el caso de uso
-- porque la regla es configurable (DUP_IGNORE_ALL_SPACES); el SP la guarda y la hace cumplir (indice UQ_ESTAMENTOS_LLAVE).
-- Lo que el SP NO cubre y decide el caso de uso: obligatoriedad y largo de la descripcion, y el bloqueo de eliminacion por uso
-- (S100-2; la FK de las tablas de aprobacion solo es la ultima defensa). @ESTADO se recibe por uniformidad y se ignora.
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_CRUD_ESTAMENTOS
    @ACCION CHAR(1), @ID INT = NULL, @DESCRIPCION VARCHAR(100) = NULL, @LLAVE VARCHAR(100) = NULL, @ESTADO BIT = NULL, @USUARIO VARCHAR(100)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    DECLARE @ahora DATETIME2(0) = SYSUTCDATETIME(), @antes NVARCHAR(MAX), @despues NVARCHAR(MAX);
    DECLARE @msg_duplicado NVARCHAR(2048) = N'el registro que se intenta crear ya se encuentra incluido dentro del parámetro';   -- texto literal de la HU TO_100
    BEGIN TRY
        BEGIN TRAN;
        IF @ACCION = 'C'
        BEGIN
            IF EXISTS (SELECT 1 FROM ADMMPP.TBL_ESTAMENTOS WITH (UPDLOCK, HOLDLOCK) WHERE STR_DESCRIPCION_LLAVE = @LLAVE) THROW 50011, @msg_duplicado, 1;
            INSERT INTO ADMMPP.TBL_ESTAMENTOS (STR_DESCRIPCION, STR_DESCRIPCION_LLAVE, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION)
            VALUES (LTRIM(RTRIM(@DESCRIPCION)), @LLAVE, @USUARIO, @ahora);
            SET @ID = SCOPE_IDENTITY();
            SET @despues = (SELECT NUM_ID_ESTAMENTO AS id, STR_DESCRIPCION AS descripcion FROM ADMMPP_PR.VW_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            INSERT INTO ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_OPERACION, NUM_ID_REGISTRO, LOB_VALOR_NUEVO)
            VALUES ('estamentos', @ahora, @USUARIO, 'CREAR', @ID, @despues);
        END
        ELSE IF @ACCION = 'U'
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_ESTAMENTOS WITH (UPDLOCK) WHERE NUM_ID_ESTAMENTO = @ID) THROW 50012, 'ERR_NO_ENCONTRADO', 1;
            IF EXISTS (SELECT 1 FROM ADMMPP.TBL_ESTAMENTOS WITH (UPDLOCK, HOLDLOCK) WHERE STR_DESCRIPCION_LLAVE = @LLAVE AND NUM_ID_ESTAMENTO <> @ID) THROW 50011, @msg_duplicado, 1;
            SET @antes = (SELECT NUM_ID_ESTAMENTO AS id, STR_DESCRIPCION AS descripcion FROM ADMMPP_PR.VW_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            UPDATE ADMMPP.TBL_ESTAMENTOS
               SET STR_DESCRIPCION = LTRIM(RTRIM(@DESCRIPCION)), STR_DESCRIPCION_LLAVE = @LLAVE,
                   STR_USUARIO_ACTUALIZACION = @USUARIO, DTM_FECHA_ACTUALIZACION = @ahora
             WHERE NUM_ID_ESTAMENTO = @ID;
            SET @despues = (SELECT NUM_ID_ESTAMENTO AS id, STR_DESCRIPCION AS descripcion FROM ADMMPP_PR.VW_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            INSERT INTO ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_OPERACION, NUM_ID_REGISTRO, LOB_VALOR_ANTERIOR, LOB_VALOR_NUEVO)
            VALUES ('estamentos', @ahora, @USUARIO, 'EDITAR', @ID, @antes, @despues);
        END
        ELSE IF @ACCION = 'D'
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_ESTAMENTOS WITH (UPDLOCK) WHERE NUM_ID_ESTAMENTO = @ID) THROW 50012, 'ERR_NO_ENCONTRADO', 1;
            SET @antes = (SELECT NUM_ID_ESTAMENTO AS id, STR_DESCRIPCION AS descripcion FROM ADMMPP_PR.VW_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID FOR JSON PATH, WITHOUT_ARRAY_WRAPPER);
            DELETE FROM ADMMPP.TBL_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID;   -- si hay uso, la FK de las aprobaciones aborta (ROLLBACK)
            INSERT INTO ADMMPP.TBL_AUDITORIA_ADMIN_TABLAS (STR_PARAMETRO, DTM_FECHA_HORA, STR_USUARIO, STR_OPERACION, NUM_ID_REGISTRO, LOB_VALOR_ANTERIOR)
            VALUES ('estamentos', @ahora, @USUARIO, 'ELIMINAR', @ID, @antes);
        END
        ELSE THROW 50014, 'ERR_ACCION_INVALIDA', 1;
        COMMIT;
        SELECT NUM_ID_ESTAMENTO, STR_DESCRIPCION, STR_USUARIO_ACTUALIZACION, DTM_FECHA_ACTUALIZACION FROM ADMMPP_PR.VW_ESTAMENTOS WHERE NUM_ID_ESTAMENTO = @ID
        UNION ALL SELECT @ID, NULL, NULL, NULL WHERE @ACCION = 'D';   -- 'D' devuelve el ID eliminado (el repositorio espera una fila)
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK;
        THROW;
    END CATCH
END;
GO
