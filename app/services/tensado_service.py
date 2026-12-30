from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from Sistema_Tensado.app.models.tensado import ClientePerfil, LogTensado, NotificacionLectura, Obra, ObraUsuario, Solicitud
from Sistema_Tensado.app.repositories.crm_repository import CrmNoDisponibleError, CrmRepository, OportunidadNoEncontradaError
from Sistema_Tensado.app.repositories.gestion_usuarios_repository import GestionUsuariosNoDisponibleError, GestionUsuariosRepository
from Sistema_Tensado.app.schemas.tensado import validar_tipo_elemento_unico


TRANSICIONES_SOLICITUD = {
    "PENDIENTE": {"APROBADA", "RECHAZADA", "CANCELADA"},
    "APROBADA": {"PENDIENTE", "EJECUTADA", "CANCELADA"},
    "RECHAZADA": set(),
    "CANCELADA": set(),
    "EJECUTADA": set(),
}


class TensadoService:
    @staticmethod
    def registrar_log(db: Session, *, entidad: str, entidad_id: int, usuario_id: int, accion: str, obra_id: int | None = None, solicitud_id: int | None = None, estado_anterior: str | None = None, estado_nuevo: str | None = None, detalle: str | None = None, datos_adicionales: dict | None = None) -> LogTensado:
        log = LogTensado(entidad=entidad, entidad_id=entidad_id, obra_id=obra_id, solicitud_id=solicitud_id, usuario_id=usuario_id, accion=accion, estado_anterior=estado_anterior, estado_nuevo=estado_nuevo, detalle=detalle, datos_adicionales=datos_adicionales)
        db.add(log)
        return log

    @staticmethod
    def obtener_obra_accesible(db: Session, obra_id: int, usuario_id: int) -> Obra:
        obra = db.get(Obra, obra_id)
        if obra is None:
            raise HTTPException(404, "Obra no encontrada")
        asignado = db.query(ObraUsuario).filter_by(obra_id=obra_id, usuario_id=usuario_id, activo=True).first()
        if obra.created_by_usuario_id != usuario_id and asignado is None:
            raise HTTPException(403, "No tiene acceso a esta obra")
        return obra

    @staticmethod
    def listar_obras(db: Session, usuario_id: int, skip: int, limit: int):
        # ROW_NUMBER evita OFFSET/FETCH, no disponible en algunos niveles de
        # compatibilidad de SQL Server usados por instalaciones existentes.
        filas = (
            db.query(
                Obra.obra_id.label("obra_id"),
                func.row_number().over(order_by=(Obra.nombre_obra.asc(), Obra.obra_id.asc())).label("fila"),
            )
            .outerjoin(
                ObraUsuario,
                (ObraUsuario.obra_id == Obra.obra_id)
                & (ObraUsuario.usuario_id == usuario_id)
                & (ObraUsuario.activo == True),  # noqa: E712
            )
            .filter(or_(Obra.created_by_usuario_id == usuario_id, ObraUsuario.obra_usuario_id.isnot(None)))
            .subquery()
        )
        return (
            db.query(Obra)
            .join(filas, filas.c.obra_id == Obra.obra_id)
            .filter(filas.c.fila > skip, filas.c.fila <= skip + limit)
            .order_by(filas.c.fila)
            .all()
        )

    @classmethod
    def crear_obra(cls, db: Session, oportunidad_id: int, usuario_id: int, token: str) -> Obra:
        if db.query(Obra).filter_by(oportunidad_id=oportunidad_id).first():
            raise HTTPException(409, "Ya existe una obra para esta oportunidad")
        try:
            oportunidad = CrmRepository.obtener_oportunidad(oportunidad_id, token)
        except OportunidadNoEncontradaError as exc:
            raise HTTPException(422, "La oportunidad indicada no existe en CRM") from exc
        except CrmNoDisponibleError as exc:
            raise HTTPException(503, "CRM no está disponible para validar la oportunidad") from exc
        obra = Obra(
            oportunidad_id=oportunidad_id,
            codigo_seguimiento=str(oportunidad["codigo_seguimiento"]),
            nombre_obra=str(oportunidad["nombre_proyecto"]),
            fecha_inicio_proyecto=oportunidad.get("fecha_inicio_proyecto"),
            created_by_usuario_id=usuario_id,
        )
        try:
            db.add(obra)
            db.flush()
            db.add(ObraUsuario(obra_id=obra.obra_id, usuario_id=usuario_id, asignado_por_usuario_id=usuario_id))
            cls.registrar_log(db, entidad="OBRA", entidad_id=obra.obra_id, obra_id=obra.obra_id, usuario_id=usuario_id, accion="CREADA", estado_nuevo=obra.estado, detalle="Obra creada desde una oportunidad de CRM", datos_adicionales={"oportunidad_id": oportunidad_id})
            db.commit()
            db.refresh(obra)
            return obra
        except Exception:
            db.rollback()
            raise

    @classmethod
    def actualizar_obra(cls, db: Session, obra: Obra, estado: str, usuario_id: int) -> Obra:
        anterior = obra.estado
        obra.estado = estado
        cls.registrar_log(db, entidad="OBRA", entidad_id=obra.obra_id, obra_id=obra.obra_id, usuario_id=usuario_id, accion="ESTADO_ACTUALIZADO", estado_anterior=anterior, estado_nuevo=estado)
        db.commit(); db.refresh(obra)
        return obra

    @classmethod
    def asignar_usuario(cls, db: Session, obra_id: int, usuario_objetivo_id: int, asignador_id: int, token: str) -> ObraUsuario:
        try:
            if not GestionUsuariosRepository.usuario_tiene_acceso_tensado(token, usuario_objetivo_id):
                raise HTTPException(422, "El usuario asignado no tiene acceso activo a TENSADO")
        except GestionUsuariosNoDisponibleError as exc:
            raise HTTPException(503, "No se pudo validar el usuario en Gestión de Usuarios") from exc
        asignacion = db.query(ObraUsuario).filter_by(obra_id=obra_id, usuario_id=usuario_objetivo_id).first()
        if asignacion and asignacion.activo:
            raise HTTPException(409, "El usuario ya tiene acceso a esta obra")
        if asignacion is None:
            asignacion = ObraUsuario(obra_id=obra_id, usuario_id=usuario_objetivo_id, asignado_por_usuario_id=asignador_id)
            db.add(asignacion)
        else:
            asignacion.activo = True; asignacion.asignado_por_usuario_id = asignador_id; asignacion.unassigned_at = None; asignacion.assigned_at = datetime.utcnow()
        db.flush()
        cls.registrar_log(db, entidad="ASIGNACION_OBRA", entidad_id=asignacion.obra_usuario_id, obra_id=obra_id, usuario_id=asignador_id, accion="ASIGNADA", detalle="Usuario autorizado para acceder a la obra", datos_adicionales={"usuario_id": usuario_objetivo_id})
        db.commit(); db.refresh(asignacion)
        return asignacion

    @classmethod
    def retirar_usuario(cls, db: Session, asignacion: ObraUsuario, usuario_id: int) -> ObraUsuario:
        asignacion.activo = False; asignacion.unassigned_at = datetime.utcnow()
        cls.registrar_log(db, entidad="ASIGNACION_OBRA", entidad_id=asignacion.obra_usuario_id, obra_id=asignacion.obra_id, usuario_id=usuario_id, accion="RETIRADA", detalle="Acceso del usuario retirado", datos_adicionales={"usuario_id": asignacion.usuario_id})
        db.commit(); db.refresh(asignacion)
        return asignacion

    @classmethod
    def crear_solicitud(cls, db: Session, obra_id: int, datos, usuario_id: int) -> Solicitud:
        solicitud = Solicitud(obra_id=obra_id, solicitado_por_usuario_id=usuario_id, **datos.model_dump())
        db.add(solicitud); db.flush()
        cls.registrar_log(db, entidad="SOLICITUD", entidad_id=solicitud.solicitud_id, obra_id=obra_id, solicitud_id=solicitud.solicitud_id, usuario_id=usuario_id, accion="CREADA", estado_nuevo=solicitud.estado)
        db.commit(); db.refresh(solicitud)
        return solicitud

    @classmethod
    def actualizar_solicitud(cls, db: Session, solicitud: Solicitud, datos, usuario_id: int) -> Solicitud:
        if solicitud.estado != "PENDIENTE":
            raise HTTPException(409, "Solo se pueden editar solicitudes en estado PENDIENTE")
        cambios = datos.model_dump(exclude_unset=True)
        cambios_auditoria = datos.model_dump(mode="json", exclude_unset=True)
        if not cambios:
            raise HTTPException(422, "Debe indicar al menos un campo a actualizar")
        for campo in ("cantidad_tensados", "cantidad_arrioste", "cantidad_pernos", "nomenclaturas"):
            if campo in cambios and cambios[campo] is None:
                raise HTTPException(422, f"{campo} no puede ser nulo")
        if "nomenclaturas" in cambios:
            # Limpia espacios y evita códigos repetidos conservando el orden recibido.
            vistos: set[str] = set()
            cambios["nomenclaturas"] = [
                codigo.strip()
                for codigo in cambios["nomenclaturas"]
                if codigo.strip() and not (codigo.strip() in vistos or vistos.add(codigo.strip()))
            ]
            cambios_auditoria["nomenclaturas"] = cambios["nomenclaturas"]
        try:
            validar_tipo_elemento_unico(
                cantidad_tensados=cambios.get("cantidad_tensados", solicitud.cantidad_tensados),
                cantidad_arrioste=cambios.get("cantidad_arrioste", solicitud.cantidad_arrioste),
                cantidad_pernos=cambios.get("cantidad_pernos", solicitud.cantidad_pernos),
                nomenclaturas=cambios.get("nomenclaturas", solicitud.nomenclaturas or []),
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        for campo, valor in cambios.items():
            setattr(solicitud, campo, valor)
        cls.registrar_log(
            db,
            entidad="SOLICITUD",
            entidad_id=solicitud.solicitud_id,
            obra_id=solicitud.obra_id,
            solicitud_id=solicitud.solicitud_id,
            usuario_id=usuario_id,
            accion="ACTUALIZADA",
            detalle="Datos de solicitud actualizados",
            datos_adicionales=cambios_auditoria,
        )
        db.commit(); db.refresh(solicitud)
        return solicitud

    @classmethod
    def cambiar_estado_solicitud(cls, db: Session, solicitud: Solicitud, datos, usuario_id: int) -> Solicitud:
        anterior = solicitud.estado
        if datos.estado == anterior:
            raise HTTPException(422, "La solicitud ya tiene ese estado")
        if datos.estado not in TRANSICIONES_SOLICITUD[anterior]:
            raise HTTPException(422, f"No se permite cambiar de {anterior} a {datos.estado}")
        if datos.estado == "APROBADA" and datos.fecha_hora_confirmada is None:
            raise HTTPException(422, "Debe indicar fecha_hora_confirmada al aprobar la solicitud")
        if datos.estado == "RECHAZADA" and not datos.motivo_rechazo:
            raise HTTPException(422, "Debe indicar el motivo de rechazo")
        solicitud.estado = datos.estado
        solicitud.observaciones_administrador = datos.observaciones_administrador
        solicitud.motivo_rechazo = datos.motivo_rechazo
        # La confirmación pertenece a la aprobación y se conserva incluso si
        # luego la solicitud pasa a EJECUTADA; Planilla y dashboards la usan.
        if datos.estado == "APROBADA":
            solicitud.fecha_hora_confirmada = datos.fecha_hora_confirmada
        elif datos.estado == "PENDIENTE":
            # Una aprobación revertida deja de tener una fecha confirmada.
            solicitud.fecha_hora_confirmada = None
        solicitud.revisado_por_usuario_id = usuario_id
        solicitud.revisado_at = datetime.utcnow()
        cls.registrar_log(db, entidad="SOLICITUD", entidad_id=solicitud.solicitud_id, obra_id=solicitud.obra_id, solicitud_id=solicitud.solicitud_id, usuario_id=usuario_id, accion=datos.estado, estado_anterior=anterior, estado_nuevo=datos.estado, detalle=datos.observaciones_administrador or datos.motivo_rechazo, datos_adicionales={"fecha_hora_confirmada": datos.fecha_hora_confirmada.isoformat() if datos.fecha_hora_confirmada else None})
        db.commit(); db.refresh(solicitud)
        return solicitud

    @staticmethod
    def mapear_empresas_por_usuario(db: Session, usuario_ids: set[int]) -> dict[int, str]:
        if not usuario_ids:
            return {}
        filas = (
            db.query(ClientePerfil.usuario_id, ClientePerfil.empresa)
            .filter(ClientePerfil.usuario_id.in_(usuario_ids))
            .all()
        )
        return {int(uid): empresa for uid, empresa in filas}

    @staticmethod
    def obtener_empresa_usuario(db: Session, usuario_id: int) -> ClientePerfil | None:
        return db.get(ClientePerfil, usuario_id)

    @staticmethod
    def guardar_empresa_usuario(db: Session, usuario_id: int, empresa: str) -> ClientePerfil:
        perfil = db.get(ClientePerfil, usuario_id)
        if perfil is None:
            perfil = ClientePerfil(usuario_id=usuario_id, empresa=empresa)
            db.add(perfil)
        else:
            perfil.empresa = empresa
        try:
            db.commit()
            db.refresh(perfil)
            return perfil
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(422, "El usuario indicado no existe en dbo.usuarios") from exc

    @staticmethod
    def listar_notificaciones_leidas(db: Session, usuario_id: int) -> list[str]:
        filas = (
            db.query(NotificacionLectura.clave_notificacion)
            .filter(NotificacionLectura.usuario_id == usuario_id)
            .order_by(NotificacionLectura.leida_at.desc(), NotificacionLectura.clave_notificacion.asc())
            .all()
        )
        return [clave for (clave,) in filas]

    @classmethod
    def marcar_notificaciones_leidas(cls, db: Session, usuario_id: int, claves: list[str]) -> list[str]:
        existentes = {
            clave
            for (clave,) in db.query(NotificacionLectura.clave_notificacion)
            .filter(
                NotificacionLectura.usuario_id == usuario_id,
                NotificacionLectura.clave_notificacion.in_(claves),
            )
            .all()
        }
        nuevas = [clave for clave in claves if clave not in existentes]
        for clave in nuevas:
            db.add(NotificacionLectura(usuario_id=usuario_id, clave_notificacion=clave))
        if nuevas:
            try:
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                raise HTTPException(422, "El usuario indicado no existe en dbo.usuarios") from exc
        return cls.listar_notificaciones_leidas(db, usuario_id)
