/* Ejecutar sobre la misma base SQL Server de Gestión de Usuarios y CRM. */
IF SCHEMA_ID(N'tensado') IS NULL EXEC(N'CREATE SCHEMA [tensado]');
GO

IF OBJECT_ID(N'tensado.obras', N'U') IS NULL
CREATE TABLE tensado.obras (
    obra_id INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tensado_obras PRIMARY KEY,
    oportunidad_id INT NOT NULL,
    codigo_seguimiento VARCHAR(50) NOT NULL,
    nombre_obra NVARCHAR(255) NOT NULL,
    fecha_inicio_proyecto DATE NULL,
    estado VARCHAR(20) NOT NULL CONSTRAINT DF_tensado_obras_estado DEFAULT 'ACTIVA',
    created_by_usuario_id INT NOT NULL,
    created_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_obras_created_at DEFAULT SYSDATETIME(),
    updated_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_obras_updated_at DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_tensado_obras_oportunidad UNIQUE (oportunidad_id),
    CONSTRAINT CK_tensado_obras_estado CHECK (estado IN ('ACTIVA', 'INACTIVA', 'FINALIZADA')),
    CONSTRAINT FK_tensado_obras_oportunidad FOREIGN KEY (oportunidad_id) REFERENCES dbo.oportunidades(id),
    CONSTRAINT FK_tensado_obras_creador FOREIGN KEY (created_by_usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO

IF OBJECT_ID(N'tensado.obra_usuarios', N'U') IS NULL
CREATE TABLE tensado.obra_usuarios (
    obra_usuario_id INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tensado_obra_usuarios PRIMARY KEY,
    obra_id INT NOT NULL,
    usuario_id INT NOT NULL,
    asignado_por_usuario_id INT NOT NULL,
    activo BIT NOT NULL CONSTRAINT DF_tensado_obra_usuarios_activo DEFAULT 1,
    assigned_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_obra_usuarios_assigned_at DEFAULT SYSDATETIME(),
    unassigned_at DATETIME2 NULL,
    created_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_obra_usuarios_created_at DEFAULT SYSDATETIME(),
    updated_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_obra_usuarios_updated_at DEFAULT SYSDATETIME(),
    CONSTRAINT UQ_tensado_obra_usuario UNIQUE (obra_id, usuario_id),
    CONSTRAINT FK_tensado_obra_usuarios_obra FOREIGN KEY (obra_id) REFERENCES tensado.obras(obra_id),
    CONSTRAINT FK_tensado_obra_usuarios_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(usuario_id),
    CONSTRAINT FK_tensado_obra_usuarios_asignador FOREIGN KEY (asignado_por_usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO

IF OBJECT_ID(N'tensado.solicitudes', N'U') IS NULL
CREATE TABLE tensado.solicitudes (
    solicitud_id INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tensado_solicitudes PRIMARY KEY,
    obra_id INT NOT NULL,
    solicitado_por_usuario_id INT NOT NULL,
    fecha_solicitada DATE NOT NULL,
    hora_solicitada TIME NOT NULL,
    cantidad_tensados INT NOT NULL CONSTRAINT DF_tensado_solicitudes_tensados DEFAULT 0,
    cantidad_arrioste INT NOT NULL CONSTRAINT DF_tensado_solicitudes_arrioste DEFAULT 0,
    cantidad_pernos INT NOT NULL CONSTRAINT DF_tensado_solicitudes_pernos DEFAULT 0,
    nomenclaturas NVARCHAR(MAX) NOT NULL CONSTRAINT DF_tensado_solicitudes_nomenclaturas DEFAULT '[]',
    estado VARCHAR(20) NOT NULL CONSTRAINT DF_tensado_solicitudes_estado DEFAULT 'PENDIENTE',
    observaciones_solicitante NVARCHAR(1000) NULL,
    observaciones_administrador NVARCHAR(1000) NULL,
    revisado_por_usuario_id INT NULL,
    revisado_at DATETIME2 NULL,
    fecha_hora_confirmada DATETIME2 NULL,
    motivo_rechazo NVARCHAR(1000) NULL,
    created_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_solicitudes_created_at DEFAULT SYSDATETIME(),
    updated_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_solicitudes_updated_at DEFAULT SYSDATETIME(),
    CONSTRAINT CK_tensado_solicitudes_cantidades CHECK (cantidad_tensados >= 0 AND cantidad_arrioste >= 0 AND cantidad_pernos >= 0),
    CONSTRAINT CK_tensado_solicitudes_nomenclaturas_json CHECK (ISJSON(nomenclaturas) = 1),
    CONSTRAINT CK_tensado_solicitudes_estado CHECK (estado IN ('PENDIENTE', 'APROBADA', 'RECHAZADA', 'CANCELADA', 'EJECUTADA')),
    CONSTRAINT FK_tensado_solicitudes_obra FOREIGN KEY (obra_id) REFERENCES tensado.obras(obra_id),
    CONSTRAINT FK_tensado_solicitudes_solicitante FOREIGN KEY (solicitado_por_usuario_id) REFERENCES dbo.usuarios(usuario_id),
    CONSTRAINT FK_tensado_solicitudes_revisor FOREIGN KEY (revisado_por_usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO

IF OBJECT_ID(N'tensado.logs', N'U') IS NULL
CREATE TABLE tensado.logs (
    log_id INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_tensado_logs PRIMARY KEY,
    entidad VARCHAR(30) NOT NULL,
    entidad_id INT NOT NULL,
    obra_id INT NULL,
    solicitud_id INT NULL,
    usuario_id INT NOT NULL,
    accion VARCHAR(50) NOT NULL,
    estado_anterior VARCHAR(20) NULL,
    estado_nuevo VARCHAR(20) NULL,
    detalle NVARCHAR(MAX) NULL,
    datos_adicionales NVARCHAR(MAX) NULL,
    created_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_logs_created_at DEFAULT SYSDATETIME(),
    CONSTRAINT CK_tensado_logs_entidad CHECK (entidad IN ('OBRA', 'ASIGNACION_OBRA', 'SOLICITUD')),
    CONSTRAINT CK_tensado_logs_json CHECK (datos_adicionales IS NULL OR ISJSON(datos_adicionales) = 1),
    CONSTRAINT FK_tensado_logs_obra FOREIGN KEY (obra_id) REFERENCES tensado.obras(obra_id),
    CONSTRAINT FK_tensado_logs_solicitud FOREIGN KEY (solicitud_id) REFERENCES tensado.solicitudes(solicitud_id),
    CONSTRAINT FK_tensado_logs_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_tensado_solicitudes_obra_estado' AND object_id = OBJECT_ID(N'tensado.solicitudes'))
CREATE INDEX IX_tensado_solicitudes_obra_estado ON tensado.solicitudes(obra_id, estado);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_tensado_solicitudes_solicitante_creacion' AND object_id = OBJECT_ID(N'tensado.solicitudes'))
CREATE INDEX IX_tensado_solicitudes_solicitante_creacion ON tensado.solicitudes(solicitado_por_usuario_id, created_at);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_tensado_solicitudes_fecha_estado' AND object_id = OBJECT_ID(N'tensado.solicitudes'))
CREATE INDEX IX_tensado_solicitudes_fecha_estado ON tensado.solicitudes(fecha_solicitada, estado);
GO
