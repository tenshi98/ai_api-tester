"""Configuración centralizada del servicio AI API Tester.

Todos los valores pueden sobreescribirse mediante variables de entorno o un
archivo ``.env`` situado en la raíz del proyecto. Las variables de entorno
tienen prioridad sobre el archivo.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
"""Ruta absoluta de la raíz del proyecto (carpeta que contiene ``app.py``)."""


class Settings(BaseSettings):
    """Parámetros de ejecución del servicio."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------
    # Identidad de la aplicación (se muestra en /docs).
    # ------------------------------------------------------------------
    app_name: str = "AI API Tester"
    app_description: str = "Tester de APIs con validación asistida por IA local (DeepSeek)."
    app_version: str = "1.0.0"

    # ------------------------------------------------------------------
    # Servidor HTTP.
    # ------------------------------------------------------------------
    app_host: str = "0.0.0.0"
    app_port: int = 8020

    # ------------------------------------------------------------------
    # Ollama (modelo local).
    # ------------------------------------------------------------------
    ollama_url: str = "http://localhost:11434/api/generate"
    ollama_model: str = "deepseek-r1"
    ollama_timeout: float = 180.0

    # ------------------------------------------------------------------
    # Peticiones HTTP a la API bajo prueba.
    # ------------------------------------------------------------------
    request_timeout: float = 10.0
    allow_private_urls: bool = False

    @property
    def static_dir(self) -> Path:
        """Ruta absoluta del directorio de archivos estáticos.

        :returns: Carpeta ``static`` del proyecto.
        :rtype: pathlib.Path
        """
        return PROJECT_ROOT / "static"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la configuración del servicio (singleton por proceso).

    El resultado se cachea para evitar releer el entorno en cada petición.
    En las pruebas se puede limpiar con ``get_settings.cache_clear()``.

    :returns: Instancia validada de la configuración.
    :rtype: server.config.Settings
    """
    return Settings()
