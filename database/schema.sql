-- ============================================================
-- ZMX / C-Trade WhatsApp NLP Bot — MSSQL schema
-- SQL Server 2019+
-- ============================================================

USE master;
GO

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'Chatbot')
BEGIN
    CREATE DATABASE Chatbot;
END
GO

USE Chatbot;
GO

IF OBJECT_ID('dbo.NlpAuditLog', 'U') IS NOT NULL DROP TABLE dbo.NlpAuditLog;
IF OBJECT_ID('dbo.BotSessions', 'U') IS NOT NULL DROP TABLE dbo.BotSessions;
IF OBJECT_ID('dbo.ProcessedMessages', 'U') IS NOT NULL DROP TABLE dbo.ProcessedMessages;
IF OBJECT_ID('dbo.Orders', 'U') IS NOT NULL DROP TABLE dbo.Orders;
IF OBJECT_ID('dbo.Portfolio', 'U') IS NOT NULL DROP TABLE dbo.Portfolio;
IF OBJECT_ID('dbo.Prices', 'U') IS NOT NULL DROP TABLE dbo.Prices;
IF OBJECT_ID('dbo.InstrumentAliases', 'U') IS NOT NULL DROP TABLE dbo.InstrumentAliases;
IF OBJECT_ID('dbo.Accounts', 'U') IS NOT NULL DROP TABLE dbo.Accounts;
IF OBJECT_ID('dbo.Instruments', 'U') IS NOT NULL DROP TABLE dbo.Instruments;
IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL DROP TABLE dbo.Users;
GO

CREATE TABLE dbo.Users (
    user_id       INT IDENTITY(1,1) PRIMARY KEY,
    phone_number  NVARCHAR(30)  NOT NULL UNIQUE,
    full_name     NVARCHAR(120) NOT NULL,
    email         NVARCHAR(150) NULL,
    is_active     BIT           NOT NULL DEFAULT 1,
    created_at    DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    updated_at    DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dbo.Accounts (
    account_id    INT IDENTITY(1,1) PRIMARY KEY,
    user_id       INT           NOT NULL UNIQUE REFERENCES dbo.Users(user_id),
    cash_balance  DECIMAL(18,4) NOT NULL DEFAULT 0,
    currency      NCHAR(3)      NOT NULL DEFAULT 'USD',
    updated_at    DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dbo.Instruments (
    instrument_id INT IDENTITY(1,1) PRIMARY KEY,
    symbol        NVARCHAR(20)   NOT NULL UNIQUE,
    name          NVARCHAR(140)  NOT NULL,
    sector        NVARCHAR(100)  NULL,
    currency      NCHAR(3)       NOT NULL DEFAULT 'USD',
    is_active     BIT            NOT NULL DEFAULT 1,
    created_at    DATETIME2      NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dbo.InstrumentAliases (
    alias_id       INT IDENTITY(1,1) PRIMARY KEY,
    instrument_id  INT NOT NULL REFERENCES dbo.Instruments(instrument_id),
    alias          NVARCHAR(120) NOT NULL UNIQUE
);
GO

CREATE TABLE dbo.Prices (
    price_id       INT IDENTITY(1,1) PRIMARY KEY,
    instrument_id  INT           NOT NULL REFERENCES dbo.Instruments(instrument_id),
    bid_price      DECIMAL(18,4) NOT NULL,
    ask_price      DECIMAL(18,4) NOT NULL,
    last_price     DECIMAL(18,4) NOT NULL,
    change_pct     DECIMAL(8,4)  NOT NULL DEFAULT 0,
    volume         BIGINT        NOT NULL DEFAULT 0,
    recorded_at    DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE NONCLUSTERED INDEX IX_Prices_Instrument_Time
    ON dbo.Prices (instrument_id, recorded_at DESC);
GO

CREATE TABLE dbo.Portfolio (
    portfolio_id   INT IDENTITY(1,1) PRIMARY KEY,
    user_id        INT           NOT NULL REFERENCES dbo.Users(user_id),
    instrument_id  INT           NOT NULL REFERENCES dbo.Instruments(instrument_id),
    quantity       INT           NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    avg_cost       DECIMAL(18,4) NOT NULL DEFAULT 0,
    total_invested DECIMAL(18,4) NOT NULL DEFAULT 0,
    updated_at     DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_Portfolio_User_Instrument UNIQUE (user_id, instrument_id)
);
GO

CREATE TABLE dbo.Orders (
    order_id       INT IDENTITY(1,1) PRIMARY KEY,
    user_id        INT           NOT NULL REFERENCES dbo.Users(user_id),
    instrument_id  INT           NOT NULL REFERENCES dbo.Instruments(instrument_id),
    order_type     NVARCHAR(4)   NOT NULL CHECK (order_type IN ('BUY', 'SELL')),
    quantity       INT           NOT NULL CHECK (quantity > 0),
    limit_price    DECIMAL(18,4) NULL,
    executed_price DECIMAL(18,4) NULL,
    status         NVARCHAR(12)  NOT NULL DEFAULT 'PENDING'
                                 CHECK (status IN ('PENDING', 'EXECUTED', 'CANCELLED', 'REJECTED')),
    notes          NVARCHAR(500) NULL,
    placed_at      DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME(),
    executed_at    DATETIME2     NULL,
    cancelled_at   DATETIME2     NULL
);
GO

CREATE NONCLUSTERED INDEX IX_Orders_User_Time
    ON dbo.Orders (user_id, placed_at DESC);
GO

CREATE TABLE dbo.ProcessedMessages (
    message_sid   NVARCHAR(80) PRIMARY KEY,
    phone_number  NVARCHAR(30) NOT NULL,
    response_text NVARCHAR(MAX) NOT NULL,
    processed_at  DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

CREATE TABLE dbo.BotSessions (
    phone_number NVARCHAR(30) NOT NULL PRIMARY KEY,
    pending_id   UNIQUEIDENTIFIER NOT NULL DEFAULT NEWID(),
    pending_json NVARCHAR(MAX) NOT NULL,
    expires_at   DATETIME2 NOT NULL
);
GO

CREATE TABLE dbo.NlpAuditLog (
    audit_id      INT IDENTITY(1,1) PRIMARY KEY,
    phone_number  NVARCHAR(30) NULL,
    message_text  NVARCHAR(MAX) NULL,
    intent        NVARCHAR(40) NULL,
    symbol        NVARCHAR(20) NULL,
    quantity      INT NULL,
    confidence    DECIMAL(5,4) NULL,
    source        NVARCHAR(30) NULL,
    response_text NVARCHAR(MAX) NULL,
    created_at    DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

PRINT 'Schema created successfully.';
GO
