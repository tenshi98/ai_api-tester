"""Lógica de dominio: pruebas de APIs y validación asistida por IA."""
import ipaddress
import json
import socket
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from server.config import Settings
from server.services.ollama import OllamaClient


class ApiTestError(Exception):
    """La petición de prueba no es válida."""


class ApiRequestError(ApiTestError):
    """La petición HTTP al endpoint probado no pudo completarse."""


@dataclass
class ApiTestResult:
    """Resultado normalizado de una prueba de API."""

    status_code: int
    response_time_ms: float
    validation: str


class ApiTesterService:
    """Ejecuta peticiones HTTP y valida la respuesta con el modelo local."""

    FALLBACK = "Validation failed."

    def __init__(self, client: OllamaClient, settings: Settings) -> None:
        """Guarda el cliente de Ollama y la configuración.

        :param client: Cliente configurado para el modelo local.
        :type client: server.services.ollama.OllamaClient
        :param settings: Configuración con timeout y política de URLs.
        :type settings: server.config.Settings
        """
        self._client = client
        self._settings = settings

    def _parse_json_object(self, raw: str, field_name: str) -> dict:
        """Convierte un campo de texto en un objeto JSON.

        :raises ApiTestError: Si el JSON es inválido o no es un objeto.
        """
        if not raw.strip():
            return {}

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ApiTestError(f"Invalid JSON in {field_name}: {exc.msg}") from exc

        if not isinstance(data, dict):
            raise ApiTestError(f"{field_name} must be a JSON object.")
        return data

    def _validate_url(self, api_url: str) -> None:
        """Valida el esquema y bloquea direcciones privadas por defecto.

        :raises ApiTestError: Si la URL no es segura o no se puede resolver.
        """
        parsed = urlparse(api_url)
        if parsed.scheme not in ("http", "https"):
            raise ApiTestError("Only http and https URLs are allowed.")
        if not parsed.hostname:
            raise ApiTestError("The URL must include a host.")

        if self._settings.allow_private_urls:
            return

        try:
            addresses = {
                info[4][0] for info in socket.getaddrinfo(parsed.hostname, None)
            }
        except socket.gaierror as exc:
            raise ApiTestError(f"Cannot resolve host: {parsed.hostname}") from exc

        for address in addresses:
            ip = ipaddress.ip_address(address)
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_multicast
            ):
                raise ApiTestError(
                    "Private, loopback and link-local addresses are not allowed. "
                    "Set ALLOW_PRIVATE_URLS=true only in trusted environments."
                )

    def test(
        self,
        api_url: str,
        method: str = "GET",
        headers: str = "",
        payload: str = "",
        expected_fields: str = "",
    ) -> ApiTestResult:
        """Prueba un endpoint y valida su respuesta con el modelo local.

        :param api_url: URL absoluta del endpoint.
        :param method: ``GET`` o ``POST``.
        :param headers: Cabeceras en formato JSON (opcional).
        :param payload: Cuerpo JSON para POST (opcional).
        :param expected_fields: Campos esperados, separados por comas.
        :returns: Código, tiempo de respuesta y validación del modelo.
        :rtype: ApiTestResult
        :raises ApiTestError: Si los datos de entrada no son válidos o la URL
            no está permitida.
        :raises ApiRequestError: Si la petición HTTP falla.
        """
        normalized_method = method.upper().strip()
        if normalized_method not in ("GET", "POST"):
            raise ApiTestError("Unsupported method. Use GET or POST.")

        headers_data = self._parse_json_object(headers, "headers")
        payload_data = self._parse_json_object(payload, "payload")
        self._validate_url(api_url)

        start = time.perf_counter()
        try:
            if normalized_method == "GET":
                response = requests.get(
                    api_url,
                    headers=headers_data,
                    timeout=self._settings.request_timeout,
                    allow_redirects=False,
                )
            else:
                response = requests.post(
                    api_url,
                    json=payload_data,
                    headers=headers_data,
                    timeout=self._settings.request_timeout,
                    allow_redirects=False,
                )
        except requests.exceptions.RequestException as exc:
            raise ApiRequestError(f"Request failed: {exc}") from exc

        elapsed_ms = (time.perf_counter() - start) * 1000

        try:
            response_data = response.json()
        except ValueError:
            response_data = response.text

        if isinstance(response_data, (dict, list)):
            rendered = json.dumps(response_data, ensure_ascii=False, indent=2)
        else:
            rendered = str(response_data)
        rendered = rendered[:4000]

        full_prompt = (
            "Analyze the following API response and check if it contains the "
            f"required fields: {expected_fields or '(none specified)'}\n\n"
            f"Status code: {response.status_code}\n"
            f"Response body:\n{rendered}\n\n"
            "Provide validation feedback and list any missing fields."
        )
        validation = self._client.generate(full_prompt, self.FALLBACK)

        return ApiTestResult(
            status_code=response.status_code,
            response_time_ms=round(elapsed_ms, 2),
            validation=validation,
        )
