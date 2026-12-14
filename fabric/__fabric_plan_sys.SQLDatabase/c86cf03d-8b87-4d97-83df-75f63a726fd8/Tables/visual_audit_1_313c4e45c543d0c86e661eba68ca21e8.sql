CREATE TABLE [c86cf03d-8b87-4d97-83df-75f63a726fd8].[visual_audit_1_313c4e45c543d0c86e661eba68ca21e8] (
    [id]                     BIGINT          IDENTITY (1, 1) NOT NULL,
    [rowId]                  NVARCHAR (2048) NOT NULL,
    [colId]                  NVARCHAR (2048) NOT NULL,
    [scenarioGuid]           NVARCHAR (255)  NULL,
    [measureGuid]            NVARCHAR (255)  NULL,
    [filterContextHash]      NVARCHAR (255)  NULL,
    [action]                 NVARCHAR (255)  NULL,
    [meta]                   NVARCHAR (MAX)  NULL,
    [oldValue]               NVARCHAR (MAX)  NULL,
    [newValue]               NVARCHAR (MAX)  NULL,
    [updatedAt]              INT             NOT NULL,
    [updatedByUPN]           NVARCHAR (320)  NOT NULL,
    [updatedBy]              NVARCHAR (128)  NOT NULL,
    [dim_dim_storeRegion]    NVARCHAR (255)  NULL,
    [dim_dim_storeStoreName] NVARCHAR (255)  NULL,
    [dim_dim_dateYear]       NVARCHAR (255)  NULL,
    [dim_dim_dateMonthName]  NVARCHAR (255)  NULL,
    PRIMARY KEY CLUSTERED ([id] ASC)
);


GO

