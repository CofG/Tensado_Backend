from dataclasses import dataclass


@dataclass(frozen=True)
class UsuarioCentral:
    usuario_id: int
    username: str
    nombre: str
    email: str
    activo: bool
    token: str
