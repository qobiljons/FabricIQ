CREATE TABLE [c86cf03d-8b87-4d97-83df-75f63a726fd8].[visual_di_1_313c4e45c543d0c86e661eba68ca21e8] (
    [id]                     BIGINT           IDENTITY (1, 1) NOT NULL,
    [rowId]                  NVARCHAR (255)   NOT NULL,
    [colId]                  NVARCHAR (255)   NOT NULL,
    [scenarioId]             INT              NULL,
    [filterContextHash]      NVARCHAR (255)   NULL,
    [updatedAt]              INT              NOT NULL,
    [updatedBy]              NVARCHAR (128)   NOT NULL,
    [dim_dim_storeRegion]    NVARCHAR (255)   NULL,
    [dim_dim_storeStoreName] NVARCHAR (255)   NULL,
    [dim_dim_dateYear]       NVARCHAR (255)   NULL,
    [dim_dim_dateMonthName]  NVARCHAR (255)   NULL,
    [measure_1]              DECIMAL (30, 10) NULL,
    [measure_2]              DECIMAL (30, 10) NULL,
    [measure_1_meta]         NVARCHAR (255)   NULL,
    [measure_2_meta]         NVARCHAR (255)   NULL,
    PRIMARY KEY CLUSTERED ([id] ASC),
    UNIQUE NONCLUSTERED ([rowId] ASC, [colId] ASC, [scenarioId] ASC, [filterContextHash] ASC)
);


GO

