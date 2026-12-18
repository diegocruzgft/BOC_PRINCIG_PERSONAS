-- TO_115: tabla administrable Segmento especial. En el banco YA existen SP_CRUD_SEGMENTOS_ESPECIALES y VW_ITEMS_SEGMENTOS_ESPECIALES,
-- pero su DDL NO esta en Kora (columnas, tipos, llaves). Estructura de SANDBOX PROPUESTA, datos FICTICIOS. ESCRITO, NO EJECUTADO.
-- TO_115 no crea SP nuevo (no es un cargue: el patron de 14 pasos no aplica): el alta/edicion/baja sigue en el
-- SP_CRUD_SEGMENTOS_ESPECIALES real, que no se modifica (su script y su mensaje de duplicado no estan disponibles).
IF OBJECT_ID('ADMMPP.TBL_SEGMENTOS_ESPECIALES', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_SEGMENTOS_ESPECIALES (
        NUM_ID_SEGMENTO_ESPECIAL INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_SEGMENTOS_ESPECIALES PRIMARY KEY,
        STR_DESCRIPCION          VARCHAR(100) NOT NULL
    );
GO
-- Estandar MPP: la vista (esquema de programas ADMMPP_PR) NO limita filas (sin TOP) y no ordena: SQL Server no garantiza el orden
-- de una vista. Criterio 2: la grilla y las listas se ordenan por Descripcion ascendente; lo aplica el repositorio con ORDER BY
-- STR_DESCRIPCION ASC (y OFFSET/FETCH segun MPP_002); la colacion de la base decide mayusculas y tildes. El Id se conserva en la
-- vista (lo usan la edicion y las listas); lo que cambia es que el FRONT ya no lo muestra (criterio 1).
CREATE OR ALTER VIEW ADMMPP_PR.VW_ITEMS_SEGMENTOS_ESPECIALES AS
SELECT NUM_ID_SEGMENTO_ESPECIAL, STR_DESCRIPCION
FROM   ADMMPP.TBL_SEGMENTOS_ESPECIALES;
GO
-- Datos ficticios (a proposito sin orden alfabetico)
INSERT INTO ADMMPP.TBL_SEGMENTOS_ESPECIALES (STR_DESCRIPCION)
SELECT v.D FROM (VALUES ('Segmento Zeta (ficticio)'), ('alfa ficticio'), ('Álamo ficticio'), ('Beta ficticio'), ('segmento beta 2 (ficticio)'),
                        ('Gamma ficticio'), ('Épsilon ficticio'), ('delta ficticio')) v(D)
WHERE NOT EXISTS (SELECT 1 FROM ADMMPP.TBL_SEGMENTOS_ESPECIALES s WHERE s.STR_DESCRIPCION = v.D);
GO
