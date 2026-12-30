/* Nuevas tablas en esquema tensado para empresa del cliente y estado de lectura de notificaciones. */
IF SCHEMA_ID(N'tensado') IS NULL EXEC(N'CREATE SCHEMA [tensado]');
GO

IF OBJECT_ID(N'tensado.cliente_perfiles', N'U') IS NULL
CREATE TABLE tensado.cliente_perfiles (
    usuario_id INT NOT NULL CONSTRAINT PK_tensado_cliente_perfiles PRIMARY KEY,
    empresa NVARCHAR(200) NOT NULL,
    created_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_cliente_perfiles_created_at DEFAULT SYSDATETIME(),
    updated_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_cliente_perfiles_updated_at DEFAULT SYSDATETIME(),
    CONSTRAINT FK_tensado_cliente_perfiles_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO

IF OBJECT_ID(N'tensado.notificacion_lecturas', N'U') IS NULL
CREATE TABLE tensado.notificacion_lecturas (
    usuario_id INT NOT NULL,
    clave_notificacion NVARCHAR(100) NOT NULL,
    leida_at DATETIME2 NOT NULL CONSTRAINT DF_tensado_notificacion_lecturas_leida_at DEFAULT SYSDATETIME(),
    CONSTRAINT PK_tensado_notificacion_lecturas PRIMARY KEY (usuario_id, clave_notificacion),
    CONSTRAINT FK_tensado_notificacion_lecturas_usuario FOREIGN KEY (usuario_id) REFERENCES dbo.usuarios(usuario_id)
);
GO
