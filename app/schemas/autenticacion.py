from pydantic import BaseModel


class PerfilUsuarioRespuesta(BaseModel):
    usuario_id: int
    username: str
    nombre: str
    email: str
    activo: bool
    empresa: str | None = None
