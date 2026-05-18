-- ============================================================
-- ZMX / C-Trade WhatsApp NLP Bot — demo data
-- Run after schema.sql
-- ============================================================

USE Chatbot;
GO

INSERT INTO dbo.Instruments (symbol, name, sector, currency) VALUES
-- ZMX / C-Trade examples from the challenge PDF.
('ECO',   'Econet Wireless Zimbabwe', 'Telecommunications', 'USD'),
('DLTA',  'Delta Corporation',         'Consumer Goods',     'USD'),
('CBZ',   'CBZ Holdings',              'Financial Services', 'USD'),
('OKZIM', 'OK Zimbabwe',               'Retail',             'USD'),
('INN',   'Innscor Africa',            'Consumer Goods',     'USD'),
('SEED',  'Seed Co Limited',           'Agriculture',        'USD'),
('HIPO',  'Hippo Valley Estates',      'Agriculture',        'USD'),
('FBC',   'FBC Holdings',              'Financial Services', 'USD'),
-- Starter-repo instruments retained so judges can test the original examples too.
('ZANACO', 'Zambia National Commercial Bank', 'Financial Services', 'USD'),
('ZCCM',   'ZCCM Investments Holdings',       'Mining',             'USD'),
('ZSUG',   'Zambia Sugar',                    'Consumer Goods',     'USD'),
('PUMA',   'Puma Energy Zambia',              'Energy',             'USD'),
('NANGA',  'Nanga Farms',                     'Agriculture',        'USD'),
('BATA',   'Bata Shoes',                      'Retail',             'USD'),
('PRIMA',  'Prima Reinsurance',               'Insurance',          'USD'),
('LAFARGE','Lafarge Zambia',                  'Construction',       'USD');
GO

INSERT INTO dbo.InstrumentAliases (instrument_id, alias)
SELECT i.instrument_id, a.alias
FROM dbo.Instruments i
JOIN (VALUES
    ('ECO', 'eco'), ('ECO', 'econet'), ('ECO', 'econet wireless'), ('ECO', 'econet wireless zimbabwe'),
    ('DLTA', 'dlta'), ('DLTA', 'delta'), ('DLTA', 'delta corporation'),
    ('CBZ', 'cbz'), ('CBZ', 'cbz holdings'),
    ('OKZIM', 'okzim'), ('OKZIM', 'ok zim'), ('OKZIM', 'ok zimbabwe'),
    ('INN', 'inn'), ('INN', 'innscor'), ('INN', 'innscor africa'),
    ('SEED', 'seed'), ('SEED', 'seed co'), ('SEED', 'seedco'),
    ('HIPO', 'hipo'), ('HIPO', 'hippo'), ('HIPO', 'hippo valley'),
    ('FBC', 'fbc'), ('FBC', 'fbc holdings'),
    ('ZANACO', 'zanaco'), ('ZANACO', 'zambia national commercial bank'),
    ('ZCCM', 'zccm'), ('ZCCM', 'zccm investments'), ('ZCCM', 'zccm investments holdings'),
    ('ZSUG', 'zsug'), ('ZSUG', 'zambia sugar'), ('ZSUG', 'sugar'),
    ('PUMA', 'puma'), ('PUMA', 'puma energy'), ('PUMA', 'puma energy zambia'),
    ('NANGA', 'nanga'), ('NANGA', 'nanga farms'),
    ('BATA', 'bata'), ('BATA', 'bata shoes'),
    ('PRIMA', 'prima'), ('PRIMA', 'prima reinsurance'),
    ('LAFARGE', 'lafarge'), ('LAFARGE', 'lafarge zambia')
) AS a(symbol, alias) ON a.symbol = i.symbol;
GO

INSERT INTO dbo.Prices (instrument_id, bid_price, ask_price, last_price, change_pct, volume)
SELECT i.instrument_id, p.bid_price, p.ask_price, p.last_price, p.change_pct, p.volume
FROM dbo.Instruments i
JOIN (VALUES
    ('ECO',   0.2700, 0.2900, 0.2800,  1.25,  125000),
    ('DLTA',  0.0780, 0.0820, 0.0800, -0.40,   84000),
    ('CBZ',   0.1600, 0.1750, 0.1700,  2.10,  210000),
    ('OKZIM', 0.0300, 0.0350, 0.0320,  0.00,  330000),
    ('INN',   0.6200, 0.6500, 0.6400,  1.75,   42000),
    ('SEED',  0.5400, 0.5700, 0.5500, -1.10,   27000),
    ('HIPO',  0.2350, 0.2500, 0.2400,  0.85,   38000),
    ('FBC',   0.1050, 0.1150, 0.1100,  1.00,   93000),
    ('ZANACO',1.1800, 1.2200, 1.2000,  0.75,  145000),
    ('ZCCM',  3.9000, 4.1000, 4.0000, -0.25,   19000),
    ('ZSUG',  2.4500, 2.5500, 2.5000,  1.20,   65000),
    ('PUMA',  1.7000, 1.8000, 1.7500,  0.30,   28000),
    ('NANGA', 0.9800, 1.0200, 1.0000,  0.00,   12000),
    ('BATA',  0.7200, 0.7800, 0.7500, -0.60,    9000),
    ('PRIMA', 0.4300, 0.4700, 0.4500,  0.40,   18000),
    ('LAFARGE',1.5200, 1.5800, 1.5500, 0.90,   31000)
) AS p(symbol, bid_price, ask_price, last_price, change_pct, volume) ON p.symbol = i.symbol;
GO

INSERT INTO dbo.Users (phone_number, full_name, email) VALUES
('+263771000001', 'Anesu Demo',     'anesu.demo@example.com'),
('+263772000002', 'Rudo Investor',  'rudo@example.com'),
('+263773000003', 'Tawanda Trader', 'tawanda@example.com'),
('+260971000001', 'Starter Demo',   'starter.demo@example.com');
GO

INSERT INTO dbo.Accounts (user_id, cash_balance, currency)
SELECT user_id, cash_balance, 'USD'
FROM dbo.Users u
JOIN (VALUES
    ('+263771000001', 5000.00),
    ('+263772000002', 1200.00),
    ('+263773000003', 850.00),
    ('+260971000001', 2500.00)
) AS b(phone_number, cash_balance) ON b.phone_number = u.phone_number;
GO

INSERT INTO dbo.Portfolio (user_id, instrument_id, quantity, avg_cost, total_invested)
SELECT u.user_id, i.instrument_id, h.quantity, h.avg_cost, h.quantity * h.avg_cost
FROM dbo.Users u
JOIN (VALUES
    ('+263771000001', 'ECO',  500, 0.2500),
    ('+263771000001', 'DLTA', 300, 0.0750),
    ('+263771000001', 'CBZ',  200, 0.1500),
    ('+263772000002', 'INN',  100, 0.6000),
    ('+263773000003', 'SEED', 150, 0.5200),
    ('+260971000001', 'ZANACO', 250, 1.1000),
    ('+260971000001', 'ZSUG',   120, 2.3000),
    ('+260971000001', 'ZCCM',    40, 3.8000)
) AS h(phone_number, symbol, quantity, avg_cost) ON h.phone_number = u.phone_number
JOIN dbo.Instruments i ON i.symbol = h.symbol;
GO

INSERT INTO dbo.Orders (user_id, instrument_id, order_type, quantity, limit_price, executed_price, status, notes, placed_at, executed_at)
SELECT u.user_id, i.instrument_id, o.order_type, o.quantity, NULL, o.executed_price, 'EXECUTED', 'Seed transaction', o.placed_at, o.placed_at
FROM dbo.Users u
JOIN (VALUES
    ('+263771000001', 'ECO',  'BUY',  500, 0.2500, DATEADD(day, -10, SYSUTCDATETIME())),
    ('+263771000001', 'DLTA', 'BUY',  300, 0.0750, DATEADD(day, -6,  SYSUTCDATETIME())),
    ('+263771000001', 'CBZ',  'BUY',  200, 0.1500, DATEADD(day, -2,  SYSUTCDATETIME())),
    ('+263772000002', 'INN',  'BUY',  100, 0.6000, DATEADD(day, -4,  SYSUTCDATETIME())),
    ('+263773000003', 'SEED', 'BUY',  150, 0.5200, DATEADD(day, -20, SYSUTCDATETIME())),
    ('+260971000001', 'ZANACO', 'BUY', 250, 1.1000, DATEADD(day, -9,  SYSUTCDATETIME())),
    ('+260971000001', 'ZSUG',   'BUY', 120, 2.3000, DATEADD(day, -5,  SYSUTCDATETIME())),
    ('+260971000001', 'ZCCM',   'BUY',  40, 3.8000, DATEADD(day, -1,  SYSUTCDATETIME()))
) AS o(phone_number, symbol, order_type, quantity, executed_price, placed_at) ON o.phone_number = u.phone_number
JOIN dbo.Instruments i ON i.symbol = o.symbol;
GO

PRINT 'Seed data inserted successfully.';
GO
