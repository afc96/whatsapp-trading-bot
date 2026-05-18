-- ============================================================
-- Optional stored procedures for manual SQL testing
-- The Python service uses parameterized queries directly, but these are useful
-- for judges and DB inspection.
-- ============================================================

USE Chatbot;
GO

CREATE OR ALTER PROCEDURE dbo.sp_GetAllPrices
AS
BEGIN
    SET NOCOUNT ON;
    SELECT i.symbol, i.name, i.currency, p.bid_price, p.ask_price, p.last_price,
           p.change_pct, p.volume, p.recorded_at
    FROM dbo.Instruments i
    CROSS APPLY (
        SELECT TOP 1 * FROM dbo.Prices px
        WHERE px.instrument_id = i.instrument_id
        ORDER BY px.recorded_at DESC
    ) p
    WHERE i.is_active = 1
    ORDER BY i.symbol;
END;
GO

CREATE OR ALTER PROCEDURE dbo.sp_GetPrice
    @symbol NVARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON;
    SELECT i.symbol, i.name, i.currency, p.bid_price, p.ask_price, p.last_price,
           p.change_pct, p.volume, p.recorded_at
    FROM dbo.Instruments i
    CROSS APPLY (
        SELECT TOP 1 * FROM dbo.Prices px
        WHERE px.instrument_id = i.instrument_id
        ORDER BY px.recorded_at DESC
    ) p
    WHERE i.symbol = UPPER(@symbol) AND i.is_active = 1;
END;
GO

CREATE OR ALTER PROCEDURE dbo.sp_GetPortfolio
    @phone_number NVARCHAR(30)
AS
BEGIN
    SET NOCOUNT ON;
    SELECT i.symbol, i.name, i.currency, pf.quantity, pf.avg_cost, pf.total_invested,
           p.last_price,
           CAST(p.last_price * pf.quantity AS DECIMAL(18,4)) AS market_value,
           CAST((p.last_price - pf.avg_cost) * pf.quantity AS DECIMAL(18,4)) AS unrealised_pnl
    FROM dbo.Portfolio pf
    JOIN dbo.Users u ON u.user_id = pf.user_id
    JOIN dbo.Instruments i ON i.instrument_id = pf.instrument_id
    CROSS APPLY (
        SELECT TOP 1 last_price FROM dbo.Prices px
        WHERE px.instrument_id = pf.instrument_id
        ORDER BY px.recorded_at DESC
    ) p
    WHERE u.phone_number = @phone_number AND pf.quantity > 0
    ORDER BY i.symbol;
END;
GO

CREATE OR ALTER PROCEDURE dbo.sp_GetAccountBalance
    @phone_number NVARCHAR(30)
AS
BEGIN
    SET NOCOUNT ON;
    SELECT a.cash_balance, a.currency, a.updated_at
    FROM dbo.Accounts a
    JOIN dbo.Users u ON u.user_id = a.user_id
    WHERE u.phone_number = @phone_number;
END;
GO

CREATE OR ALTER PROCEDURE dbo.sp_GetOrderHistory
    @phone_number NVARCHAR(30),
    @limit INT = 10
AS
BEGIN
    SET NOCOUNT ON;
    SELECT TOP (@limit) o.order_id, i.symbol, i.currency, o.order_type, o.quantity,
           o.limit_price, o.executed_price, o.status, o.placed_at, o.executed_at
    FROM dbo.Orders o
    JOIN dbo.Users u ON u.user_id = o.user_id
    JOIN dbo.Instruments i ON i.instrument_id = o.instrument_id
    WHERE u.phone_number = @phone_number
    ORDER BY o.placed_at DESC;
END;
GO

PRINT 'Stored procedures created successfully.';
GO
