CREATE TABLE [c86cf03d-8b87-4d97-83df-75f63a726fd8].[blend_dimension_mappings] (
    [workloadId]     NVARCHAR (128) NOT NULL,
    [targetVisualId] NVARCHAR (128) NOT NULL,
    [meta]           NVARCHAR (MAX) NOT NULL,
    [etag]           NVARCHAR (128) NOT NULL,
    [updatedAt]      INT            NOT NULL,
    [updatedBy]      NVARCHAR (128) NOT NULL,
    CONSTRAINT [PK_blend_dimension_mappings] PRIMARY KEY CLUSTERED ([workloadId] ASC, [targetVisualId] ASC)
);


GO

