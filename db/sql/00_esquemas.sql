-- SANDBOX HU-VIV_018. SQL Server (sin ejecutar: no hay SQL Server en el entorno de construccion).
-- Scripts repetibles: se pueden correr varias veces. Separador de lotes: GO (sqlcmd / SSMS).
-- Orden: 00, 01, 02, 03, 05, 06 (VIV_018); 10 a 16 (TO_100, VIV_023). Reinicio del sandbox: 99_reiniciar_sandbox.sql
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'ADMMPP')    EXEC('CREATE SCHEMA ADMMPP');
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = 'ADMMPP_PR') EXEC('CREATE SCHEMA ADMMPP_PR');
GO
