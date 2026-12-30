from datetime import date, datetime, time
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator


EstadoObra = Literal["ACTIVA", "INACTIVA", "FINALIZADA"]
EstadoSolicitud = Literal["PENDIENTE", "APROBADA", "RECHAZADA", "CANCELADA", "EJECUTADA"]


# Las nomenclaturas son identificadores, no cantidades.  Por ello la parte
# numérica se conserva como texto: ``ANC-1.10`` no se transforma mediante un
# float y puede distinguirse de ``ANC-1.1`` si el negocio así lo requiere.
PATRON_NOMENCLATURA = re.compile(r"^(ANC|ARR|PER)-([1-9]\d*)(?:[.,](\d+))?$", re.IGNORECASE)
EJEMPLOS_NOMENCLATURAS = ["ANC-1", "ANC-1.12", "ANC-1.5", "ARR-2", "PER-3.25"]


def _elementos_activos(
    cantidad_tensados: int,
    cantidad_arrioste: int,
    cantidad_pernos: int,
    nomenclaturas: list[str],
) -> list[tuple[str, int]]:
    conteos = [
        ("Tensado", cantidad_tensados),
        ("Pernos", cantidad_pernos),
        ("Arriostres", cantidad_arrioste),
    ]
    activos = [(nombre, cantidad) for nombre, cantidad in conteos if cantidad > 0]
    if activos:
        return activos

    # Si las cantidades vienen en 0 pero hay nomenclaturas, derivar por prefijo real.
    por_prefijo = {"ANC": 0, "PER": 0, "ARR": 0}
    for codigo in nomenclaturas or []:
        coincidencia = PATRON_NOMENCLATURA.fullmatch(codigo.strip())
        if coincidencia:
            por_prefijo[coincidencia.group(1).upper()] += 1
    conteos_prefijo = [
        ("Tensado", por_prefijo["ANC"]),
        ("Pernos", por_prefijo["PER"]),
        ("Arriostres", por_prefijo["ARR"]),
    ]
    return [(nombre, cantidad) for nombre, cantidad in conteos_prefijo if cantidad > 0]


def validar_tipo_elemento_unico(
    cantidad_tensados: int,
    cantidad_arrioste: int,
    cantidad_pernos: int,
    nomenclaturas: list[str],
) -> None:
    conteos = {
        "ANC": cantidad_tensados,
        "ARR": cantidad_arrioste,
        "PER": cantidad_pernos,
    }
    prefijos_con_cantidad = [prefijo for prefijo, cantidad in conteos.items() if cantidad > 0]
    if len(prefijos_con_cantidad) > 1:
        raise ValueError(
            "Solo se permite un tipo de elemento por solicitud "
            "(cantidad_tensados, cantidad_arrioste o cantidad_pernos)."
        )

    prefijos_nomenclaturas: set[str] = set()
    for codigo in nomenclaturas or []:
        coincidencia = PATRON_NOMENCLATURA.fullmatch(codigo.strip())
        if coincidencia:
            prefijos_nomenclaturas.add(coincidencia.group(1).upper())

    if len(prefijos_nomenclaturas) > 1:
        raise ValueError(
            "Las nomenclaturas no pueden mezclar distintos tipos de elemento (ANC, ARR, PER)."
        )

    if not prefijos_con_cantidad and not prefijos_nomenclaturas:
        raise ValueError(
            "Debe indicar al menos un elemento mediante una cantidad mayor que 0 o nomenclaturas."
        )

    if prefijos_con_cantidad and prefijos_nomenclaturas:
        prefijo_cantidad = prefijos_con_cantidad[0]
        prefijo_nomenclatura = next(iter(prefijos_nomenclaturas))
        if prefijo_cantidad != prefijo_nomenclatura:
            raise ValueError(
                f"Las nomenclaturas con prefijo {prefijo_nomenclatura} no coinciden "
                f"con la cantidad activa (se esperaba prefijo {prefijo_cantidad})."
            )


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
    empresa: str | None = None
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

    @model_validator(mode="after")
    def validar_elementos(self):
        validar_tipo_elemento_unico(
            cantidad_tensados=self.cantidad_tensados,
            cantidad_arrioste=self.cantidad_arrioste,
            cantidad_pernos=self.cantidad_pernos,
            nomenclaturas=self.nomenclaturas,
        )
        return self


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
    empresa: str | None = None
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

    @computed_field
    @property
    def tipos_elemento(self) -> list[str]:
        return [
            nombre
            for nombre, _ in _elementos_activos(
                self.cantidad_tensados,
                self.cantidad_arrioste,
                self.cantidad_pernos,
                self.nomenclaturas,
            )
        ]

    @computed_field
    @property
    def tipo_elemento(self) -> str | None:
        tipos = self.tipos_elemento
        if not tipos:
            return None
        return tipos[0] if len(tipos) == 1 else "Mixto"

    @computed_field
    @property
    def resumen_elementos(self) -> str | None:
        activos = _elementos_activos(
            self.cantidad_tensados,
            self.cantidad_arrioste,
            self.cantidad_pernos,
            self.nomenclaturas,
        )
        if not activos:
            return None
        return ", ".join(f"{nombre} ({cantidad})" for nombre, cantidad in activos)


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


class ClienteEmpresaActualizar(BaseModel):
    empresa: str = Field(min_length=1, max_length=200)

    @field_validator("empresa")
    @classmethod
    def normalizar_empresa(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La empresa no puede estar vacía")
        return limpio


class ClienteEmpresaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    usuario_id: int
    empresa: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class NotificacionesLeidasCrear(BaseModel):
    clave_notificacion: str | None = Field(default=None, max_length=100)
    claves: list[str] | None = None

    @model_validator(mode="after")
    def validar_claves(self):
        crudo: list[str] = []
        if self.clave_notificacion is not None:
            crudo.append(self.clave_notificacion)
        if self.claves is not None:
            crudo.extend(self.claves)

        normalizadas: list[str] = []
        vistas: set[str] = set()
        for item in crudo:
            clave = item.strip()
            if not clave:
                continue
            if len(clave) > 100:
                raise ValueError("Cada clave_notificacion debe tener como máximo 100 caracteres")
            if clave not in vistas:
                vistas.add(clave)
                normalizadas.append(clave)

        if not normalizadas:
            raise ValueError("Debe indicar al menos una clave_notificacion o elemento en claves")

        self.claves = normalizadas
        return self

    def obtener_claves(self) -> list[str]:
        return list(self.claves or [])


class NotificacionesLeidasRespuesta(BaseModel):
    claves: list[str]
