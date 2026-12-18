-- HU-VIV_020. Tipo de parametro NUEVO de Vivienda (mismo criterio del piloto VIV_018; ver docs/PUNTO_TECNICO_RP_ACTUAL_VIVIENDA.md).
-- Estandar MPP: ADMMPP.TBL_VIV_<PLURAL>. Se usa TASAS_RENTAB_POND_ACT: es el plural de la tabla real de Libre Inversion
-- (TBL_TASAS_RENTAB_POND_ACT, segun Kora) con el modulo VIV. Abreviatura TRPA en nombres de constraints (limite de 30).
-- Llave (CA2): Segmento + Linea + Rango_inferior_RP_actual + Cluster + Rango_cluster. Estructura PROPUESTA: el DDL real
-- no esta en Kora. Porcentajes en puntos porcentuales (12.5 = 12,5 %), 4 decimales.
-- Las reglas de negocio (rango S020-5, Piso<=Techo S020-6, escala S020-2, ponderacion S020-3) NO van en la base: son del caso
-- de uso y deben poder activarse/desactivarse sin cambiar la base. Por eso no hay CHECK de rango, solo la llave y las FK.
IF OBJECT_ID('ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT (
        STR_SEGMENTO                 VARCHAR(100)  NOT NULL,
        STR_LINEA                    VARCHAR(100)  NOT NULL,
        NUM_RANGO_INFERIOR_RP_ACTUAL DECIMAL(15,4) NOT NULL,   -- 10 enteros + 4 decimales
        STR_CLUSTER                  VARCHAR(100)  NOT NULL,
        STR_RANGO_CLUSTER            VARCHAR(100)  NOT NULL,
        NUM_PISO_RP_ACTUAL           DECIMAL(9,4)  NOT NULL,
        NUM_TECHO_RP_ACTUAL          DECIMAL(9,4)  NOT NULL,
        NUM_POND_PORTAFOLIO_ACTUAL   DECIMAL(9,4)  NOT NULL,   -- Parametro_ponderacion_portafolio_actual
        NUM_POND_PORTAFOLIO_NUEVO    DECIMAL(9,4)  NOT NULL,   -- Parametro_ponderacion_portafolio_nuevo
        DTM_FECHA_CARGUE             DATETIME2(0)  NOT NULL,   -- UTC
        STR_USUARIO_CARGUE           VARCHAR(100)  NOT NULL,
        CONSTRAINT PK_VIV_TRPA PRIMARY KEY (STR_SEGMENTO, STR_LINEA, NUM_RANGO_INFERIOR_RP_ACTUAL, STR_CLUSTER, STR_RANGO_CLUSTER),
        CONSTRAINT FK_VIV_TRPA_SEGMENTO   FOREIGN KEY (STR_SEGMENTO)      REFERENCES ADMMPP.TBL_SEGMENTOS (STR_NOMBRE),
        CONSTRAINT FK_VIV_TRPA_LINEA      FOREIGN KEY (STR_LINEA)         REFERENCES ADMMPP.TBL_VIV_LINEAS_CREDITO (STR_NOMBRE),
        CONSTRAINT FK_VIV_TRPA_CLUSTER    FOREIGN KEY (STR_CLUSTER)       REFERENCES ADMMPP.TBL_CLUSTERS (STR_NOMBRE),
        CONSTRAINT FK_VIV_TRPA_RANGO_CLUS FOREIGN KEY (STR_RANGO_CLUSTER) REFERENCES ADMMPP.TBL_RANGOS_CLUSTER (STR_NOMBRE)
    );
GO
