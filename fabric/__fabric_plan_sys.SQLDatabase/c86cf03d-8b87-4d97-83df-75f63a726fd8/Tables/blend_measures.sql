CREATE TABLE [c86cf03d-8b87-4d97-83df-75f63a726fd8].[blend_measures] (
    [id]        NVARCHAR (128) NOT NULL,
    [name]      NVARCHAR (255) NOT NULL,
    [meta]      NVARCHAR (MAX) NOT NULL,
    [createdAt] INT            NOT NULL,
    [createdBy] NVARCHAR (128) NOT NULL,
    [updatedAt] INT            NOT NULL,
    [updatedBy] NVARCHAR (128) NOT NULL,
    CONSTRAINT [PK_blend_measures] PRIMARY KEY CLUSTERED ([id] ASC)
);


GO

CREATE NONCLUSTERED INDEX [idx_blend_measures_name]
    ON [c86cf03d-8b87-4d97-83df-75f63a726fd8].[blend_measures]([name] ASC);


GO

