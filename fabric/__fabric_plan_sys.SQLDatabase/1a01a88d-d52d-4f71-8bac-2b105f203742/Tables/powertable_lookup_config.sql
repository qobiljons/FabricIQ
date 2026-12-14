CREATE TABLE [1a01a88d-d52d-4f71-8bac-2b105f203742].[powertable_lookup_config] (
    [id]                  INT              IDENTITY (1, 1) NOT NULL,
    [sourceEntityId]      INT              NOT NULL,
    [sourceEntityType]    INT              NOT NULL,
    [relationshipMapping] NVARCHAR (MAX)   NULL,
    [lookupsourceId]      INT              NOT NULL,
    [lookupKey]           NVARCHAR (255)   NULL,
    [lookupValue]         NVARCHAR (MAX)   NULL,
    [sourceId]            INT              NOT NULL,
    [status]              INT              CONSTRAINT [DF_9cdd5919af14d6c8ded1258b9ca] DEFAULT ((10)) NOT NULL,
    [createdBy]           NVARCHAR (128)   NOT NULL,
    [updatedBy]           NVARCHAR (128)   NOT NULL,
    [createdAt]           INT              NOT NULL,
    [updatedAt]           INT              NOT NULL,
    [recordGuid]          UNIQUEIDENTIFIER CONSTRAINT [DF_powertable_lookup_config_recordGuid] DEFAULT (newsequentialid()) NOT NULL,
    CONSTRAINT [PK_39a062b26e8fd0d3e2bf74d01c9] PRIMARY KEY CLUSTERED ([id] ASC),
    CONSTRAINT [FK_44ada73e90ba9eb593ec9ae3d0c] FOREIGN KEY ([sourceId]) REFERENCES [1a01a88d-d52d-4f71-8bac-2b105f203742].[powertable_source] ([id])
);


GO

CREATE UNIQUE NONCLUSTERED INDEX [UQ_powertable_lookup_config_recordGuid]
    ON [1a01a88d-d52d-4f71-8bac-2b105f203742].[powertable_lookup_config]([recordGuid] ASC);


GO

