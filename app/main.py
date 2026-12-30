from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from Sistema_Tensado.app.api.routes.autenticacion import router as autenticacion_router
from Sistema_Tensado.app.api.routes.clientes import router as clientes_router
from Sistema_Tensado.app.api.routes.logs import router as logs_router
from Sistema_Tensado.app.api.routes.notificaciones import router as notificaciones_router
from Sistema_Tensado.app.api.routes.obras import router as obras_router
from Sistema_Tensado.app.api.routes.solicitudes import router as solicitudes_router
from Sistema_Tensado.app.core.config import AUTO_CREATE_TABLES
from Sistema_Tensado.app.core.database import Base, engine
from Sistema_Tensado.app.models import ClientePerfil, LogTensado, NotificacionLectura, Obra, ObraUsuario, Solicitud  # noqa: F401


if AUTO_CREATE_TABLES:
    if engine.dialect.name == "mssql":
        with engine.begin() as conexion:
            conexion.execute(text("IF SCHEMA_ID(N'tensado') IS NULL EXEC(N'CREATE SCHEMA [tensado]')"))
    Base.metadata.create_all(
        bind=engine,
        tables=[tabla for tabla in Base.metadata.tables.values() if tabla.schema == "tensado"],
    )


app = FastAPI(title="API Tensado", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Sistema"])
def inicio():
    return {"mensaje": "API de Tensado funcionando correctamente"}

app.include_router(autenticacion_router)
app.include_router(clientes_router)
app.include_router(notificaciones_router)
app.include_router(obras_router)
app.include_router(solicitudes_router)
app.include_router(logs_router)

