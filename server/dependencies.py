"""Dependencias reutilizables para inyección en las rutas HTTP."""
from typing import Annotated

from fastapi import Depends

from server.config import Settings, get_settings
from server.services.api_tester import ApiTesterService
from server.services.ollama import OllamaClient

SettingsDep = Annotated[Settings, Depends(get_settings)]
"""Alias de tipo para inyectar la configuración del servicio."""


def get_ollama_client(settings: SettingsDep) -> OllamaClient:
    """Construye un cliente de Ollama con la configuración actual."""
    return OllamaClient(settings)


OllamaClientDep = Annotated[OllamaClient, Depends(get_ollama_client)]
"""Alias de tipo para inyectar el cliente de Ollama en una ruta."""


def get_api_tester_service(
    settings: SettingsDep,
    client: OllamaClientDep,
) -> ApiTesterService:
    """Construye el tester de APIs con la configuración y el cliente actuales."""
    return ApiTesterService(client, settings)


ApiTesterServiceDep = Annotated[ApiTesterService, Depends(get_api_tester_service)]
"""Alias de tipo para inyectar el tester de APIs en una ruta."""
