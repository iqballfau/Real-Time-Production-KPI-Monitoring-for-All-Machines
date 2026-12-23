-- MAC demo database. All data is simulated.
IF DB_ID('MAC_Demo') IS NULL CREATE DATABASE MAC_Demo;
GO
ALTER DATABASE MAC_Demo SET RECOVERY SIMPLE;
GO
USE MAC_Demo;
GO
CREATE TABLE dbo.Machine (
  MachineId       int          NOT NULL PRIMARY KEY,
  MachineCode     varchar(10)  NOT NULL UNIQUE,
  Area            varchar(20)  NOT NULL,
  Protocol        varchar(20)  NOT NULL,
  IdealRatePerHour int         NOT NULL
);
CREATE TABLE dbo.Product (
  ProductId   int         NOT NULL PRIMARY KEY,
  ProductType varchar(20) NOT NULL
);
CREATE TABLE dbo.MachineReading (            -- written by Node-RED
  ReadingId   bigint IDENTITY PRIMARY KEY,
  MachineId   int          NOT NULL REFERENCES dbo.Machine,
  ReadAt      datetime2(0) NOT NULL,
  Status      varchar(10)  NOT NULL,
  ProductId   int          NOT NULL REFERENCES dbo.Product,
  TotalCount  int          NOT NULL,
  GoodCount   int          NOT NULL,
  PlannedMin  decimal(9,2) NOT NULL,
  DowntimeMin decimal(9,2) NOT NULL,
  OEE         decimal(5,4) NULL,
  INDEX IX_Reading (MachineId, ReadAt DESC)
);
CREATE TABLE dbo.ProductionHourly (
  MachineId   int          NOT NULL REFERENCES dbo.Machine,
  HourStart   datetime2(0) NOT NULL,
  ProductId   int          NOT NULL REFERENCES dbo.Product,
  PlannedMin  decimal(5,2) NOT NULL,
  DowntimeMin decimal(5,2) NOT NULL,
  TotalCount  int          NOT NULL,
  GoodCount   int          NOT NULL,
  PRIMARY KEY (MachineId, HourStart)
);
CREATE TABLE dbo.DowntimeEvent (
  EventId     int IDENTITY PRIMARY KEY,
  MachineId   int          NOT NULL REFERENCES dbo.Machine,
  StartAt     datetime2(0) NOT NULL,
  DurationMin decimal(6,2) NOT NULL,
  Reason      varchar(30)  NOT NULL
);
GO
-- OEE = Availability x Performance x Quality
CREATE VIEW dbo.vw_WeeklyOEE AS
WITH s AS (
  SELECT m.MachineCode, m.Area,
         DATEADD(week, DATEDIFF(week, 0, DATEADD(day, -1, h.HourStart)), 0) AS WeekStart,
         SUM(h.PlannedMin)                    AS PlannedMin,
         SUM(h.PlannedMin - h.DowntimeMin)    AS RunMin,
         SUM(h.TotalCount)                    AS TotalCount,
         SUM(h.GoodCount)                     AS GoodCount,
         SUM((h.PlannedMin - h.DowntimeMin) / 60.0 * m.IdealRatePerHour) AS IdealCount
  FROM dbo.ProductionHourly h
  JOIN dbo.Machine m ON m.MachineId = h.MachineId
  GROUP BY m.MachineCode, m.Area,
           DATEADD(week, DATEDIFF(week, 0, DATEADD(day, -1, h.HourStart)), 0)
)
SELECT MachineCode, Area, CAST(WeekStart AS date) AS WeekStart,
       RunMin / NULLIF(PlannedMin, 0)                         AS Availability,
       TotalCount / NULLIF(IdealCount, 0)                     AS Performance,
       1.0 * GoodCount / NULLIF(TotalCount, 0)                AS Quality,
       RunMin / NULLIF(PlannedMin, 0)
         * TotalCount / NULLIF(IdealCount, 0)
         * GoodCount / NULLIF(TotalCount, 0)                  AS OEE,
       TotalCount, PlannedMin - RunMin                        AS DowntimeMin
FROM s;
GO
-- Latest reading per machine, used by the Power BI status table
CREATE VIEW dbo.vw_LatestStatus AS
SELECT m.MachineCode AS Machine, m.Area, r.Status, p.ProductType,
       r.OEE AS ShiftOEE, r.TotalCount, r.ReadAt
FROM dbo.Machine m
CROSS APPLY (SELECT TOP 1 * FROM dbo.MachineReading x
             WHERE x.MachineId = m.MachineId
             ORDER BY x.ReadAt DESC) r
JOIN dbo.Product p ON p.ProductId = r.ProductId;
GO
