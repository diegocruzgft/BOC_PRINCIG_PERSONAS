-- HU TO_117. SANDBOX, SIN EJECUTAR. En el real NO se crea una tabla nueva: el historico sale de las tablas existentes
-- TBL_CASTIGOS_ABONO_CRED, TBL_TASAS_USURA, TBL_PORCENTAJE_DEPOSITOS_ACT, TBL_VALOR_PI_MAX y TBL_MODELO_TASAS_CANDADO (sus columnas
-- reales de usuario, fecha de creacion y valor NO se conocen: ver docs/ola4) y se consulta con el get-audit EXISTENTE
-- (FileLoadControlRepository.get_audit). Aqui una tabla unica ficticia y su vista solo para modelar esa consulta.
-- No hay SP nuevo: el repositorio consulta la vista con parametros (el filtro de fechas en hora de Colombia lo resuelve el caso
-- de uso, que entrega los limites en UTC). No se toca ningun SP ni vista existente.
IF OBJECT_ID('ADMMPP.TBL_HIST_VALOR_UNICO', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_HIST_VALOR_UNICO (
        NUM_ID_HIST_VALOR_UNICO INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_HIST_VALOR_UNICO PRIMARY KEY,
        STR_PARAM_TYPE VARCHAR(60) NOT NULL, STR_PRODUCTO VARCHAR(30) NOT NULL, STR_USUARIO VARCHAR(100) NOT NULL,
        NUM_VALOR DECIMAL(18,6) NOT NULL, DTM_FECHA_CARGUE DATETIME2(0) NOT NULL);  -- UTC
GO
CREATE OR ALTER VIEW ADMMPP_PR.VW_HIST_VALOR_UNICO AS
SELECT NUM_ID_HIST_VALOR_UNICO, STR_PARAM_TYPE, STR_PRODUCTO, STR_USUARIO, NUM_VALOR, DTM_FECHA_CARGUE
FROM ADMMPP.TBL_HIST_VALOR_UNICO;
GO
