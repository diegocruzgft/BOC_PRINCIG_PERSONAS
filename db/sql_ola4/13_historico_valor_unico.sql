-- HU TO_117. SANDBOX, SIN EJECUTAR. En el real NO se crea una tabla nueva: el historico sale de las tablas existentes
-- TBL_CASTIGOS_ABONO_CRED, TBL_TASAS_USURA, TBL_PORCENTAJE_DEPOSITOS_ACT, TBL_VALOR_PI_MAX y TBL_MODELO_TASAS_CANDADO (sus columnas
-- reales de usuario, fecha de creacion y valor NO se conocen: ver docs/ola4). Aqui una tabla unica ficticia solo para modelar la consulta.
IF OBJECT_ID('ADMMPP.TBL_HIST_VALOR_UNICO', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_HIST_VALOR_UNICO (
        ID INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_HIST_VALOR_UNICO PRIMARY KEY,
        PARAM_TYPE VARCHAR(60) NOT NULL, PRODUCTO VARCHAR(30) NOT NULL, USUARIO VARCHAR(100) NOT NULL,
        VALOR DECIMAL(18,6) NOT NULL, FECHA_CARGUE DATETIME2(0) NOT NULL);  -- UTC
GO
-- Consulta del historico para un rango de fechas en hora de Colombia, inclusivo en ambos extremos, mas reciente primero.
-- La validacion de rol, fechas, maximo de 12 meses y el mensaje "Sin informacion..." las hace el caso de uso (history.py);
-- aqui solo la consulta. 'SA Pacific Standard Time' = UTC-5 sin horario de verano (Colombia).
CREATE OR ALTER PROCEDURE ADMMPP_PR.SP_GET_HISTORICO_VALOR_UNICO
    @PARAM_TYPE VARCHAR(60), @FECHA_INICIO DATE, @FECHA_FIN DATE
AS
BEGIN
    SET NOCOUNT ON;
    IF @FECHA_INICIO IS NULL OR @FECHA_FIN IS NULL THROW 50010, 'El rango de fechas es obligatorio.', 1;
    IF @FECHA_FIN < @FECHA_INICIO THROW 50011, 'La fecha fin debe ser mayor o igual a la fecha inicial', 1;
    SELECT PRODUCTO, USUARIO, CONVERT(VARCHAR(19), CAST(FECHA_CARGUE AS DATETIMEOFFSET) AT TIME ZONE 'SA Pacific Standard Time', 120) AS FECHA_CARGUE_COLOMBIA, VALOR
    FROM ADMMPP.TBL_HIST_VALOR_UNICO
    WHERE PARAM_TYPE = @PARAM_TYPE
      AND CAST(CAST(FECHA_CARGUE AS DATETIMEOFFSET) AT TIME ZONE 'SA Pacific Standard Time' AS DATE) BETWEEN @FECHA_INICIO AND @FECHA_FIN
    ORDER BY FECHA_CARGUE DESC, ID DESC;
END;
GO
