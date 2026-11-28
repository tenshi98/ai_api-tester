"""Modelos de respuesta del tester de APIs."""
from pydantic import BaseModel, Field


class ApiTestResponse(BaseModel):
    """Resultado de probar un endpoint externo."""

    status_code: int = Field(..., description="Código de estado devuelto por la API.")
    response_time_ms: float = Field(..., description="Tiempo de respuesta en milisegundos.")
    validation: str = Field(..., description="Validación generada por el modelo.")
