from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    mqtt_host: str = Field(description = "MQTT broker hostname")
    mqtt_port: int = Field(ge=1, le=65535, description = "MQTT broker port")

    mqtt_keepalive: int = 60
    mqtt_seconds_interval:float = 2.0
    mqtt_publish_warning_interval: int = 12

    topics_gps: str = "vessel/telemetry/gps"
    topics_engine: str = "vessel/telemetry/engine"

    consumer_queue_max_size: int = 1000

    queue_drp_rate_interval: int = 100

    speed_drp_threshold: float = 8.0

    latency__max_acceptable: float = 20.0


    model_config = SettingsConfigDict(
        env_prefix = "VESSEL_",
        env_file=".env",
        extra="ignore",
    )
settings = Settings()    