from sqlalchemy import Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Index, Integer, JSON, String, Text, Time, Unicode, UniqueConstraint
from sqlalchemy.sql import func

from Sistema_Tensado.app.core.database import Base


class Obra(Base):
    __tablename__ = "obras"
    __table_args__ = (
        UniqueConstraint("oportunidad_id", name="UQ_tensado_obras_oportunidad"),
        CheckConstraint("estado IN ('ACTIVA', 'INACTIVA', 'FINALIZADA')", name="CK_tensado_obras_estado"),
        {"schema": "tensado"},
    )

    obra_id = Column(Integer, primary_key=True)
    oportunidad_id = Column(Integer, ForeignKey("dbo.oportunidades.id"), nullable=False, index=True)
    codigo_seguimiento = Column(String(50), nullable=False)
    nombre_obra = Column(Unicode(255), nullable=False)
    fecha_inicio_proyecto = Column(Date)
    estado = Column(String(20), nullable=False, default="ACTIVA", server_default="ACTIVA")
    created_by_usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
    updated_at = Column(DateTime, nullable=False, server_default=func.sysdatetime(), onupdate=func.sysdatetime())


class ObraUsuario(Base):
    __tablename__ = "obra_usuarios"
    __table_args__ = (
        UniqueConstraint("obra_id", "usuario_id", name="UQ_tensado_obra_usuario"),
        {"schema": "tensado"},
    )

    obra_usuario_id = Column(Integer, primary_key=True)
    obra_id = Column(Integer, ForeignKey("tensado.obras.obra_id"), nullable=False, index=True)
    usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), nullable=False, index=True)
    asignado_por_usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), nullable=False)
    activo = Column(Boolean, nullable=False, default=True, server_default="1")
    assigned_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
    unassigned_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
    updated_at = Column(DateTime, nullable=False, server_default=func.sysdatetime(), onupdate=func.sysdatetime())


class Solicitud(Base):
    __tablename__ = "solicitudes"
    __table_args__ = (
        CheckConstraint("cantidad_tensados >= 0 AND cantidad_arrioste >= 0 AND cantidad_pernos >= 0", name="CK_tensado_solicitudes_cantidades"),
        CheckConstraint("estado IN ('PENDIENTE', 'APROBADA', 'RECHAZADA', 'CANCELADA', 'EJECUTADA')", name="CK_tensado_solicitudes_estado"),
        Index("IX_tensado_solicitudes_obra_estado", "obra_id", "estado"),
        Index("IX_tensado_solicitudes_solicitante_creacion", "solicitado_por_usuario_id", "created_at"),
        Index("IX_tensado_solicitudes_fecha_estado", "fecha_solicitada", "estado"),
        {"schema": "tensado"},
    )

    solicitud_id = Column(Integer, primary_key=True)
    obra_id = Column(Integer, ForeignKey("tensado.obras.obra_id"), nullable=False, index=True)
    solicitado_por_usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), nullable=False, index=True)
    fecha_solicitada = Column(Date, nullable=False)
    hora_solicitada = Column(Time, nullable=False)
    cantidad_tensados = Column(Integer, nullable=False, default=0, server_default="0")
    cantidad_arrioste = Column(Integer, nullable=False, default=0, server_default="0")
    cantidad_pernos = Column(Integer, nullable=False, default=0, server_default="0")
    nomenclaturas = Column(JSON(none_as_null=True), nullable=False, default=list, server_default="'[]'")
    estado = Column(String(20), nullable=False, default="PENDIENTE", server_default="PENDIENTE")
    observaciones_solicitante = Column(Unicode(1000))
    observaciones_administrador = Column(Unicode(1000))
    revisado_por_usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"))
    revisado_at = Column(DateTime)
    fecha_hora_confirmada = Column(DateTime)
    motivo_rechazo = Column(Unicode(1000))
    created_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
    updated_at = Column(DateTime, nullable=False, server_default=func.sysdatetime(), onupdate=func.sysdatetime())


class LogTensado(Base):
    __tablename__ = "logs"
    __table_args__ = (
        CheckConstraint("entidad IN ('OBRA', 'ASIGNACION_OBRA', 'SOLICITUD')", name="CK_tensado_logs_entidad"),
        {"schema": "tensado"},
    )

    log_id = Column(Integer, primary_key=True)
    entidad = Column(String(30), nullable=False)
    entidad_id = Column(Integer, nullable=False)
    obra_id = Column(Integer, ForeignKey("tensado.obras.obra_id"), index=True)
    solicitud_id = Column(Integer, ForeignKey("tensado.solicitudes.solicitud_id"), index=True)
    usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), nullable=False, index=True)
    accion = Column(String(50), nullable=False)
    estado_anterior = Column(String(20))
    estado_nuevo = Column(String(20))
    detalle = Column(Text)
    datos_adicionales = Column(JSON(none_as_null=True))
    created_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())


class ClientePerfil(Base):
    __tablename__ = "cliente_perfiles"
    __table_args__ = {"schema": "tensado"}

    usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), primary_key=True)
    empresa = Column(Unicode(200), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
    updated_at = Column(DateTime, nullable=False, server_default=func.sysdatetime(), onupdate=func.sysdatetime())


class NotificacionLectura(Base):
    __tablename__ = "notificacion_lecturas"
    __table_args__ = {"schema": "tensado"}

    usuario_id = Column(Integer, ForeignKey("dbo.usuarios.usuario_id"), primary_key=True)
    clave_notificacion = Column(Unicode(100), primary_key=True)
    leida_at = Column(DateTime, nullable=False, server_default=func.sysdatetime())
