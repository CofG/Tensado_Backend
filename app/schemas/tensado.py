from datetime import date, datetime, time
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


EstadoObra = Literal["ACTIVA", "INACTIVA", "FINALIZADA"]
EstadoSolicitud = Literal["PENDIENTE", "APROBADA", "RECHAZADA", "CANCELADA", "EJECUTADA"]


# Las nomenclaturas son identificadores, no cantidades.  Por ello la parte
# numérica se conserva como texto: ``ANC-1.10`` no se transforma mediante un
# float y puede distinguirse de ``ANC-1.1`` si el negocio así lo requiere.
PATRON_NOMENCLATURA = re.compile(r"^(ANC|ARR|PER)-([1-9]\d*)(?:[.,](\d+))?$", re.IGNORECASE)
EJEMPLOS_NOMENCLATURAS = ["ANC-1", "ANC-1.12", "ANC-1.5", "ARR-2", "PER-3.25"]


class NomenclaturasSolicitud(BaseModel):
    """Campos compartidos para las nomenclaturas de una solicitud."""

    nomenclaturas: list[str] = Field(
        default_factory=list,
        description=(
            "Lista de códigos ANC, ARR o PER. Cada código usa el formato "
            "PREFIJO-número, con una parte decimal opcional (por ejemplo, ANC-1.12)."
        ),
        examples=[EJEMPLOS_NOMENCLATURAS],
    )

    @field_validator("nomenclaturas")
    @classmethod
    def validar_nomenclaturas(cls, nomenclaturas: list[str]) -> list[str]:
        normalizadas: list[str] = []
        vistas: set[str] = set()

        for nomenclatura in nomenclaturas:
            codigo = nomenclatura.strip()
            coincidencia = PATRON_NOMENCLATURA.fullmatch(codigo)
            if coincidencia is None:
                raise ValueError(
                    "Cada nomenclatura debe tener el formato ANC-, ARR- o PER- "
                    "seguido de un número positivo y una parte decimal opcional; "
                    "por ejemplo, ANC-1.12"
                )

            prefijo, entero, decimal = coincidencia.groups()
            codigo = f"{prefijo.upper()}-{entero}"
            if decimal is not None:
                # Se acepta coma al ingresar, pero la API siempre responde y
                # persiste el separador decimal canónico: punto.
                codigo = f"{codigo}.{decimal}"
            if codigo not in vistas:
                vistas.add(codigo)
                normalizadas.append(codigo)

        return normalizadas


class ObraCrear(BaseModel):
    oportunidad_id: int = Field(gt=0)


class ObraActualizar(BaseModel):
    estado: EstadoObra | None = None


class ObraRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    obra_id: int
    oportunidad_id: int
    codigo_seguimiento: str
    nombre_obra: str
    fecha_inicio_proyecto: date | None
    estado: EstadoObra
    created_by_usuario_id: int
    created_at: datetime
    updated_at: datetime


class ObraUsuarioCrear(BaseModel):
    usuario_id: int = Field(gt=0)


class ObraUsuarioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    obra_usuario_id: int
    obra_id: int
    usuario_id: int
    asignado_por_usuario_id: int
    activo: bool
    assigned_at: datetime
    unassigned_at: datetime | None
    created_at: datetime
    updated_at: datetime


class SolicitudCrear(NomenclaturasSolicitud):
    fecha_solicitada: date
    hora_solicitada: time
    cantidad_tensados: int = Field(default=0, ge=0)
    cantidad_arrioste: int = Field(default=0, ge=0)
    cantidad_pernos: int = Field(default=0, ge=0)
    observaciones_solicitante: str | None = Field(default=None, max_length=1000)


class SolicitudActualizar(BaseModel):
    fecha_solicitada: date | None = None
    hora_solicitada: time | None = None
    cantidad_tensados: int | None = Field(default=None, ge=0)
    cantidad_arrioste: int | None = Field(default=None, ge=0)
    cantidad_pernos: int | None = Field(default=None, ge=0)
    nomenclaturas: list[str] | None = Field(
        default=None,
        description=(
            "Lista de códigos ANC, ARR o PER, con decimal opcional; por ejemplo, ANC-1.12."
        ),
        examples=[EJEMPLOS_NOMENCLATURAS],
    )
    observaciones_solicitante: str | None = Field(default=None, max_length=1000)

    @field_validator("nomenclaturas")
    @classmethod
    def validar_nomenclaturas(cls, nomenclaturas: list[str] | None) -> list[str] | None:
        if nomenclaturas is None:
            return None
        return NomenclaturasSolicitud.validar_nomenclaturas(nomenclaturas)


class SolicitudEstadoActualizar(BaseModel):
    estado: EstadoSolicitud
    fecha_hora_confirmada: datetime | None = None
    observaciones_administrador: str | None = Field(default=None, max_length=1000)
    motivo_rechazo: str | None = Field(default=None, max_length=1000)


class SolicitudRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    solicitud_id: int
    obra_id: int
    solicitado_por_usuario_id: int
    fecha_solicitada: date
    hora_solicitada: time
    cantidad_tensados: int
    cantidad_arrioste: int
    cantidad_pernos: int
    nomenclaturas: list[str]
    estado: EstadoSolicitud
    observaciones_solicitante: str | None
    observaciones_administrador: str | None
    revisado_por_usuario_id: int | None
    revisado_at: datetime | None
    fecha_hora_confirmada: datetime | None
    motivo_rechazo: str | None
    created_at: datetime
    updated_at: datetime


class LogRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    log_id: int
    entidad: str
    entidad_id: int
    obra_id: int | None
    solicitud_id: int | None
    usuario_id: int
    accion: str
    estado_anterior: str | None
    estado_nuevo: str | None
    detalle: str | None
    datos_adicionales: dict[str, Any] | list[Any] | None
    created_at: datetime
