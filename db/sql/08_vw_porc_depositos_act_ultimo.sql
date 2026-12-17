-- TO_113: vista del ULTIMO cargue (fecha, usuario y ultimo valor) del parametro % disponibilidad de depositos actuales.
-- En el banco ya existen TBL_PORCENTAJE_DEPOSITOS_ACT y SP_GET_PORC_DEPOSITOS_ACT, pero su DDL NO esta en Kora: no se sabe si la
-- tabla guarda historial ni los nombres de sus columnas. Aqui se crea una tabla y una vista de SANDBOX con nombres propios; en el
-- real basta con crear la vista sobre TBL_PORCENTAJE_DEPOSITOS_ACT (ver docs/CAMBIOS_POR_CAPA.md). ESCRITO, NO EJECUTADO.
IF OBJECT_ID('ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX (
        ID_CARGUE      INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_PORC_DEP_ACT_SBX PRIMARY KEY,
        VALOR          DECIMAL(9,4)  NOT NULL,   -- porcentaje; regla 0..100 es SUSTITUTO (la real no se conoce)
        USUARIO_CARGUE VARCHAR(100)  NOT NULL,
        FECHA_CARGUE   DATETIME2(0)  NOT NULL CONSTRAINT DF_PORC_DEP_ACT_SBX_F DEFAULT SYSUTCDATETIME()   -- UTC
    );
GO
-- Una fila: el ultimo cargue. Sin criterios de ordenamiento de cara al usuario (HU). Si no hay cargues devuelve 0 filas
-- (el backend responde ultimo_cargue = null y el mensaje configurado).
CREATE OR ALTER VIEW ADMMPP.VW_PORC_DEPOSITOS_ACT_ULTIMO AS
SELECT TOP (1) FECHA_CARGUE, USUARIO_CARGUE, VALOR
FROM   ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX
ORDER BY ID_CARGUE DESC;
GO
