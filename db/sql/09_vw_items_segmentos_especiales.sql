-- TO_115: tabla administrable Segmento especial. En el banco YA existen SP_CRUD_SEGMENTOS_ESPECIALES y VW_ITEMS_SEGMENTOS_ESPECIALES,
-- pero su DDL NO esta en Kora (columnas, tipos, llaves). Estructura de SANDBOX PROPUESTA, datos FICTICIOS. ESCRITO, NO EJECUTADO.
IF OBJECT_ID('ADMMPP.SEGMENTOS_ESPECIALES', 'U') IS NULL
    CREATE TABLE ADMMPP.SEGMENTOS_ESPECIALES (
        ID_SEGMENTO_ESPECIAL INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_SEGMENTOS_ESPECIALES PRIMARY KEY,
        DESCRIPCION          VARCHAR(100) NOT NULL
    );
GO
-- Criterio 2: la grilla y las listas se ordenan por Descripcion ascendente (alfabetico; la colacion de la base decide mayusculas y tildes).
-- OJO: ORDER BY en una vista solo vale con TOP y SQL Server no garantiza ese orden al consultarla; por eso el backend repite el
-- ORDER BY (paginado con OFFSET/FETCH segun MPP_002). El Id se conserva en la vista (lo usan la edicion y las listas); lo que
-- cambia es que el FRONT ya no lo muestra (criterio 1).
CREATE OR ALTER VIEW ADMMPP.VW_ITEMS_SEGMENTOS_ESPECIALES AS
SELECT TOP (100) PERCENT ID_SEGMENTO_ESPECIAL, DESCRIPCION
FROM   ADMMPP.SEGMENTOS_ESPECIALES
ORDER BY DESCRIPCION ASC, ID_SEGMENTO_ESPECIAL ASC;
GO
-- Datos ficticios (a proposito sin orden alfabetico)
INSERT INTO ADMMPP.SEGMENTOS_ESPECIALES (DESCRIPCION)
SELECT v.D FROM (VALUES ('Segmento Zeta (ficticio)'), ('alfa ficticio'), ('Álamo ficticio'), ('Beta ficticio'), ('segmento beta 2 (ficticio)'),
                        ('Gamma ficticio'), ('Épsilon ficticio'), ('delta ficticio')) v(D)
WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.SEGMENTOS_ESPECIALES s WHERE s.DESCRIPCION = v.D);
GO
