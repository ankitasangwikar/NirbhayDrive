"""HTTP adapter for Sumit's Risk Intelligence module (feature/risk-intelligence).

The backend never calculates risk itself: it forwards data to the engine and
stores exactly what the engine returns.
"""
import logging
from typing import Literal, Optional

import httpx

from app.config import settings
from app.errors import ServiceUnavailableError, UnprocessableError, UpstreamError

logger = logging.getLogger("nirbhay.risk_engine")

ASSESS_PATH = "/api/v1/assess"
COUNTERFACTUAL_PATH = "/api/v1/counterfactual"
HEALTH_PATH = "/health"


class RiskEngineClient:
    def __init__(self, base_url: str, timeout: float, transport: Optional[httpx.AsyncBaseTransport] = None) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.transport = transport

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    def _client(self, timeout: Optional[float] = None) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.base_url, timeout=timeout or self.timeout, transport=self.transport)

    async def status(self) -> Literal["connected", "unreachable", "not_configured"]:
        if not self.configured:
            return "not_configured"
        try:
            async with self._client(timeout=2) as client:
                response = await client.get(HEALTH_PATH)
            return "connected" if response.status_code == 200 else "unreachable"
        except httpx.HTTPError:
            return "unreachable"

    async def assess(self, payload: dict) -> dict:
        return await self._post(ASSESS_PATH, payload)

    async def counterfactual(self, payload: dict) -> dict:
        return await self._post(COUNTERFACTUAL_PATH, payload)

    async def _post(self, path: str, payload: dict) -> dict:
        if not self.configured:
            raise ServiceUnavailableError(
                "Risk Intelligence engine is not configured (RISK_ENGINE_URL is empty). Live integration pending."
            )
        try:
            async with self._client() as client:
                response = await client.post(path, json=payload)
        except httpx.TimeoutException:
            raise ServiceUnavailableError("Risk Intelligence engine timed out")
        except httpx.HTTPError as exc:
            logger.warning("Risk engine unreachable: %s", type(exc).__name__)
            raise ServiceUnavailableError("Risk Intelligence engine is unreachable")

        if response.status_code == 422:
            raise UnprocessableError("Risk engine rejected the input", details=_safe_json(response).get("detail"))
        if response.status_code >= 400:
            raise UpstreamError(f"Risk engine returned HTTP {response.status_code}")
        data = _safe_json(response)
        if not data:
            raise UpstreamError("Risk engine returned an invalid response")
        return data


def _safe_json(response: httpx.Response) -> dict:
    try:
        data = response.json()
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def get_risk_engine() -> RiskEngineClient:
    """FastAPI dependency (overridden with a mock transport in unit tests)."""
    return RiskEngineClient(settings.RISK_ENGINE_URL, settings.RISK_ENGINE_TIMEOUT_SECONDS)
