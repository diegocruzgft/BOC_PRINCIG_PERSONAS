-- Reinicio del SANDBOX (solo datos del parametro y su auditoria; no toca catalogos ficticios). Sin ejecutar.
-- NUNCA correr contra una base real.
DELETE FROM ADMMPP.TBL_VIV_TASAS_OPEX;
DELETE FROM ADMMPP.TBL_VIV_AUDITORIA_TASAS_OPEX;
DELETE FROM ADMMPP.TBL_PORC_DEPOSITOS_ACT_SANDBOX;   -- TO_113
-- TO_115: la tabla ficticia de segmentos especiales se repone con 09_vw_items_segmentos_especiales.sql (no se borra aqui)
GO
