CREATE TABLE [1a01a88d-d52d-4f71-8bac-2b105f203742].[powertable_attachment] (
    [id]               INT            IDENTITY (1, 1) NOT NULL,
    [sourceId]         INT            NOT NULL,
    [columnName]       NVARCHAR (255) NOT NULL,
    [rowId]            NVARCHAR (512) NOT NULL,
    [rowMeta]          NVARCHAR (MAX) NULL,
    [fileName]         NVARCHAR (255) NOT NULL,
    [originalFileName] NVARCHAR (255) NOT NULL,
    [fileSize]         INT            NOT NULL,
    [mimeType]         VARCHAR (100)  NOT NULL,
    [fileExtension]    VARCHAR (10)   NOT NULL,
    [status]           INT            CONSTRAINT [DF_51ae28d8eab1e0d34e7144eba86] DEFAULT ((10)) NOT NULL,
    [createdAt]        INT            NOT NULL,
    [updatedAt]        INT            NOT NULL,
    [createdBy]        NVARCHAR (128) NOT NULL,
    [updatedBy]        NVARCHAR (128) NOT NULL,
    [storageRowId]     NVARCHAR (512) NULL,
    CONSTRAINT [PK_a57e6509e53e6c853ac46a40662] PRIMARY KEY CLUSTERED ([id] ASC),
    CONSTRAINT [FK_2bd05b1cc85a67483bedbced9c3] FOREIGN KEY ([sourceId]) REFERENCES [1a01a88d-d52d-4f71-8bac-2b105f203742].[powertable_source] ([id])
);


GO

