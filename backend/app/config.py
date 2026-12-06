import os
from dotenv import load_dotenv

load_dotenv()

VALID_ALERT_THRESHOLDS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


class Settings:
    """All configuration comes from environment variables (see .env.example)."""

    def __init__(self) -> None:
        self.APP_NAME: str = os.environ.get("APP_NAME", "NIRBHAY DRIVE Backend")
        self.APP_VERSION: str = "1.0.0"
        self.MONGO_URL: str = os.environ["MONGO_URL"]
        self.DB_NAME: str = os.environ["DB_NAME"]
        self.CORS_ORIGINS: list[str] = [
            origin.strip() for origin in os.environ["CORS_ORIGINS"].split(",") if origin.strip()
        ]
        # Empty RISK_ENGINE_URL = Sumit's module not connected yet (risk endpoints return 503).
        self.RISK_ENGINE_URL: str = os.environ.get("RISK_ENGINE_URL", "").strip().rstrip("/")
        self.RISK_ENGINE_TIMEOUT_SECONDS: float = float(os.environ.get("RISK_ENGINE_TIMEOUT_SECONDS", "5"))
        self.ALERT_MIN_SEVERITY: str = os.environ.get("ALERT_MIN_SEVERITY", "MEDIUM").strip().upper()
        if self.ALERT_MIN_SEVERITY not in VALID_ALERT_THRESHOLDS:
            raise ValueError(f"ALERT_MIN_SEVERITY must be one of {VALID_ALERT_THRESHOLDS}")


settings = Settings()
