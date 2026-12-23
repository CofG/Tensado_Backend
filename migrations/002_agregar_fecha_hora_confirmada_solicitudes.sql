/* Para instalaciones donde ya se ejecutó la migración 001. */
IF COL_LENGTH(N'tensado.solicitudes', N'fecha_hora_confirmada') IS NULL
    ALTER TABLE tensado.solicitudes ADD fecha_hora_confirmada DATETIME2 NULL;
GO
