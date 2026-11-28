"""Rutas HTTP del tester de APIs.

Expone la página de inicio y el endpoint ``/test_api/``. La lógica se delega
en :class:`server.services.api_tester.ApiTesterService`.
"""
import logging
from typing import Annotated

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import FileResponse

from server.config import get_settings
from server.dependencies import ApiTesterServiceDep
from server.schemas.responses import ApiTestResponse
from server.services.api_tester import ApiRequestError, ApiTestError
from server.services.ollama import OllamaRequestError, OllamaResponseError

logger = logging.getLogger(__name__)

router = APIRouter()
"""Enrutador con los endpoints públicos del servicio."""


@router.get("/", response_class=FileResponse, summary="Sirve la interfaz web")
def serve_homepage() -> FileResponse:
    """Devuelve el archivo ``static/index.html``."""
    settings = get_settings()
    return FileResponse(settings.static_dir / "index.html")


@router.post("/test_api/", response_model=ApiTestResponse, summary="Prueba y valida una API")
def test_api(
    service: ApiTesterServiceDep,
    api_url: Annotated[str, Form(description="URL absoluta del endpoint.")],
    method: Annotated[str, Form(description="Método HTTP: GET o POST.")] = "GET",
    headers: Annotated[str, Form(description="Cabeceras en JSON (opcional).")] = "",
    payload: Annotated[str, Form(description="Cuerpo JSON para POST (opcional).")] = "",
    expected_fields: Annotated[str, Form(description="Campos esperados separados por comas.")] = "",
) -> ApiTestResponse:
    """Ejecuta la petición y valida la respuesta con el modelo local.

    :raises fastapi.HTTPException: ``400`` si los datos no son válidos;
        ``502`` si la API externa falla; ``500`` si falla Ollama.
    """
    try:
        result = service.test(api_url, method, headers, payload, expected_fields)
    except ApiRequestError as exc:
        logger.error("Fallo al probar la API externa: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ApiTestError as exc:
        logger.error("Petición de prueba inválida: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OllamaRequestError as exc:
        logger.error("Fallo al contactar con Ollama: %s", exc)
        raise HTTPException(
            status_code=500,
            detail=f"Request to Ollama failed: {exc}",
        ) from exc
    except OllamaResponseError as exc:
        logger.error("Respuesta inválida de Ollama: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ApiTestResponse(
        status_code=result.status_code,
        response_time_ms=result.response_time_ms,
        validation=result.validation,
    )
