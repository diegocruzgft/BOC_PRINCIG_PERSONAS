-- SANDBOX HU-VIV_018. SQL Server (sin ejecutar: no hay SQL Server en el entorno de construccion).
-- Scripts repetibles: se pueden correr varias veces. Separador de lotes: GO (sqlcmd / SSMS).
-- Orden: 00, 01, 02, 03, 04, 05, 06; RP Actual: 20..24; configuracion de columnas Excel (TBL_CONF_GRID): 25 y 26. Reinicio del sandbox: 99_reiniciar_sandbox.sql
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'ADMMPP')    EXEC('CREATE SCHEMA ADMMPP');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'ADMMPP_PR') EXEC('CREATE SCHEMA ADMMPP_PR');
GO
