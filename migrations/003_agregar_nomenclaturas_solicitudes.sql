/* Para instalaciones donde la tabla tensado.solicitudes ya existe. */
IF COL_LENGTH(N'tensado.solicitudes', N'nomenclaturas') IS NULL
    ALTER TABLE tensado.solicitudes
        ADD nomenclaturas NVARCHAR(MAX) NOT NULL
            CONSTRAINT DF_tensado_solicitudes_nomenclaturas DEFAULT '[]';
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.check_constraints
    WHERE name = N'CK_tensado_solicitudes_nomenclaturas_json'
      AND parent_object_id = OBJECT_ID(N'tensado.solicitudes')
)
    ALTER TABLE tensado.solicitudes
        ADD CONSTRAINT CK_tensado_solicitudes_nomenclaturas_json
        CHECK (ISJSON(nomenclaturas) = 1);
GO
