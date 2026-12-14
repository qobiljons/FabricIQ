CREATE TABLE [1a01a88d-d52d-4f71-8bac-2b105f203742].[blend_dimension_mappings] (
    [workloadId]     NVARCHAR (128) NOT NULL,
    [targetVisualId] NVARCHAR (128) NOT NULL,
    [meta]           NVARCHAR (MAX) NOT NULL,
    [etag]           NVARCHAR (128) NOT NULL,
    [updatedAt]      INT            NOT NULL,
    [updatedBy]      NVARCHAR (128) NOT NULL,
    CONSTRAINT [PK_blend_dimension_mappings] PRIMARY KEY CLUSTERED ([workloadId] ASC, [targetVisualId] ASC)
);


GO

