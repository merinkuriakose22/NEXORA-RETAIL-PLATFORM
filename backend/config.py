
from pydantic import Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # --------------------------------------------------------
    # APPLICATION
    # --------------------------------------------------------

    app_name: str = "Retail Agentic Platform"

    app_secret: str
    staff_api_key: str

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    database_url: str

    # --------------------------------------------------------
    # MONGODB
    # --------------------------------------------------------

    mongodb_url: str = ""
    mongodb_database: str = "retail_agent"

    # --------------------------------------------------------
    # REDIS
    # --------------------------------------------------------

    redis_url: str = ""

    # --------------------------------------------------------
    # KAFKA
    # --------------------------------------------------------

    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_enabled: bool = False

    # --------------------------------------------------------
    # GROQ LLM
    # --------------------------------------------------------

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"

    # --------------------------------------------------------
    # OTP CONFIGURATION
    # --------------------------------------------------------

    otp_mode: str = Field(
        default="console",
        validation_alias=AliasChoices(
            "OTP_DELIVERY",
            "OTP_MODE",
            "otp_mode",
        ),
    )

    otp_ttl_seconds: int = 300

    # --------------------------------------------------------
    # INVENTORY RESERVATION
    # --------------------------------------------------------

    stock_hold_minutes: int = 120

    # --------------------------------------------------------
    # EXCHANGE CONFIGURATION
    # --------------------------------------------------------

    exchange_token_minutes: int = 30

    # --------------------------------------------------------
    # MCP CONFIGURATION
    # --------------------------------------------------------

    mcp_server_command: str = ""
    mcp_server_args: list[str] = Field(
        default_factory=list
    )

    # --------------------------------------------------------
    # PYDANTIC SETTINGS
    # --------------------------------------------------------

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )


# ------------------------------------------------------------
# GLOBAL SETTINGS INSTANCE
# ------------------------------------------------------------

settings = Settings()
