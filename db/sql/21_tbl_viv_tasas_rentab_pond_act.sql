-- HU-VIV_020. Tipo de parametro NUEVO de Vivienda (ver docs/PUNTO_TECNICO_RP_ACTUAL_VIVIENDA.md).
-- Estandar MPP: ADMMPP.TBL_VIV_<PLURAL>. Se usa TASAS_RENTAB_POND_ACT: es el plural de la tabla real de Libre Inversion
-- (TBL_TASAS_RENTAB_POND_ACT, segun Kora) con el modulo VIV. Abreviatura TRPA en nombres de constraints (limite de 30).
-- Estructura alineada al estilo de las tablas VIV reales (TBL_VIV_COSTO_RIESGO): id identity, catalogos por ID, porcentajes como
-- FRACCION decimal(9,6) (12,5 % = 0.125000), STR_USUARIO_CREACION / DTM_FECHA_CREACION. La Linea se guarda en la columna
-- NUM_ID_PRODUCTOS_TIPO_CREDITO (nombre real de la Linea en VIV_015/VIV_016). El DDL real de esta tabla NO existe: PROPUESTA.
-- Llave (CA2): Segmento + Linea + Rango_inferior_RP_actual + Cluster + Rango_cluster.
-- Las reglas de negocio por confirmar (escala S020-2, ponderacion S020-3, Piso<=Techo S020-6) NO van en la base: son del caso de
-- uso. Los rangos S020-5 y los decimales los valida el SP (paso 5). Por eso no hay CHECK de rango, solo la llave y las FK.
IF OBJECT_ID('ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT', 'U') IS NULL
    CREATE TABLE ADMMPP.TBL_VIV_TASAS_RENTAB_POND_ACT (
        NUM_ID_TASA_RENTAB_POND_ACT   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_VIV_TRPA PRIMARY KEY,
        NUM_ID_SEGMENTO               INT           NOT NULL,
        NUM_ID_PRODUCTOS_TIPO_CREDITO INT           NOT NULL,   -- la Linea
        NUM_RANGO_INFERIOR_RP_ACTUAL  DECIMAL(16,6) NOT NULL,   -- fraccion; -9999999999 % = -99999999.99
        NUM_ID_CLUSTER                INT           NOT NULL,
        NUM_ID_RANGO_CLUSTER          INT           NOT NULL,
        NUM_PISO_RP_ACTUAL            DECIMAL(9,6)  NOT NULL,   -- fraccion
        NUM_TECHO_RP_ACTUAL           DECIMAL(9,6)  NOT NULL,   -- fraccion
        NUM_POND_PORTAFOLIO_ACTUAL    DECIMAL(9,6)  NOT NULL,   -- Parametro_ponderacion_portafolio_actual (fraccion)
        NUM_POND_PORTAFOLIO_NUEVO     DECIMAL(9,6)  NOT NULL,   -- Parametro_ponderacion_portafolio_nuevo (fraccion)
        STR_USUARIO_CREACION          VARCHAR(100)  NOT NULL,
        DTM_FECHA_CREACION            DATETIME2(3)  NOT NULL,   -- UTC
        CONSTRAINT UQ_VIV_TRPA UNIQUE (NUM_ID_SEGMENTO, NUM_ID_PRODUCTOS_TIPO_CREDITO, NUM_RANGO_INFERIOR_RP_ACTUAL, NUM_ID_CLUSTER, NUM_ID_RANGO_CLUSTER),
        CONSTRAINT FK_VIV_TRPA_SEGMENTO   FOREIGN KEY (NUM_ID_SEGMENTO)               REFERENCES ADMMPP.TBL_SEGMENTOS (NUM_ID_SEGMENTO),
        CONSTRAINT FK_VIV_TRPA_LINEA      FOREIGN KEY (NUM_ID_PRODUCTOS_TIPO_CREDITO) REFERENCES ADMMPP.TBL_VIV_LINEAS_CREDITO (NUM_ID_LINEA),
        CONSTRAINT FK_VIV_TRPA_CLUSTER    FOREIGN KEY (NUM_ID_CLUSTER)                REFERENCES ADMMPP.TBL_CLUSTERS (NUM_ID_CLUSTER),
        CONSTRAINT FK_VIV_TRPA_RANGO_CLUS FOREIGN KEY (NUM_ID_RANGO_CLUSTER)          REFERENCES ADMMPP.TBL_RANGOS_CLUSTER (NUM_ID_RANGO_CLUSTER)
    );
GO
