-- TO_113: vista del parametro % disponibilidad de depositos actuales (la HU pide el ULTIMO cargue: fecha, usuario y ultimo valor).
-- En el banco ya existen TBL_PORCENTAJE_DEPOSITOS_ACT y SP_GET_PORC_DEPOSITOS_ACT, pero su DDL NO esta en Kora: no se sabe si la
-- tabla guarda historial ni los nombres de sus columnas. Aqui se crea una tabla y una vista de SANDBOX con nombres propios; en el
-- real basta con crear la vista sobre TBL_PORCENTAJE_DEPOSITOS_ACT (ver docs/CAMBIOS_POR_CAPA.md). ESCRITO, NO EJECUTADO.
-- TO_113 no crea SP de cargue (el patron de 14 pasos no aplica): solo vista; el guardado del sandbox es un INSERT parametrizado del
-- repositorio y en el banco lo hace el saveParam existente. No se modifica ningun SP real.
IF OBJECT_ID('ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX (
        NUM_ID_CARGUE      INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_PORC_DEP_ACT_SBX PRIMARY KEY,
        NUM_VALOR          DECIMAL(9,4)  NOT NULL,   -- porcentaje; regla 0..100 es SUSTITUTO (la real no se conoce)
        STR_USUARIO_CARGUE VARCHAR(100)  NOT NULL,
        DTM_FECHA_CARGUE   DATETIME2(0)  NOT NULL CONSTRAINT DF_PORC_DEP_ACT_SBX_FECHA DEFAULT SYSUTCDATETIME()   -- UTC
    );
GO
-- Estandar MPP: la vista NO limita filas (sin TOP) ni ordena. El ultimo cargue lo toma el repositorio con
-- ORDER BY NUM_ID_CARGUE DESC OFFSET 0 ROWS FETCH NEXT 1 ROWS ONLY (MPP_002). Sin cargues devuelve 0 filas
-- (el backend responde ultimo_cargue = null y el mensaje configurado).
CREATE OR ALTER VIEW ADMMPP_PR.VW_PORC_DEPOSITOS_ACT AS
SELECT NUM_ID_CARGUE, NUM_VALOR, STR_USUARIO_CARGUE, DTM_FECHA_CARGUE
FROM   ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX;
GO
