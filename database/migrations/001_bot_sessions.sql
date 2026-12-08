-- Apply to the existing application database before starting the new app.
SET XACT_ABORT ON;

IF OBJECT_ID('dbo.BotSessions', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.BotSessions (
        phone_number NVARCHAR(30) NOT NULL PRIMARY KEY,
        pending_id   UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
        pending_json NVARCHAR(MAX) NOT NULL,
        expires_at   DATETIME2 NOT NULL
    );
END;
GO
