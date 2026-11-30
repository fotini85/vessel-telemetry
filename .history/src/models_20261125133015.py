"""
Τυπωμένα data models. Κάθε μήνυμα που περνάει μέσα από το σύστημα
έχει σαφές, validated σχήμα — όχι γυμνά dicts.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Annotated, Literal, Union

from pydantic import BaseModel, Field, ConfigDict, TypeAdapter


class TelemetryKind(str, Enum):
    GPS = "gps"
    ENGINE = "engine"


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vessel_id: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    # Αύξων αριθμός ανά πλοίο και ανά ρεύμα. Το MQTT δεν εγγυάται ούτε σειρά
    # μεταξύ topics ούτε μοναδική παράδοση (QoS 1 = at-least-once), οπότε ο
    # μόνος τρόπος να διακρίνεις «χάθηκε μήνυμα» από «άργησε» είναι ρητός
    # μετρητής στην πηγή.
    seq: int = Field(ge=0)
    measured_at: datetime        # ΚΑΜΙΑ default_factory


    
class GpsReading(Reading):
    kind: Literal[TelemetryKind.GPS] = TelemetryKind.GPS
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_knots: float = Field(ge=0)
    heading_deg: float = Field(ge=0, lt=360)
    
    
    


class EngineReading(Reading):
    kind: Literal[TelemetryKind.ENGINE] = TelemetryKind.ENGINE
    rpm: int = Field(ge=0, description="στροφές ανά λεπτό")
    fuel_level_pct: float = Field(ge=0, le=100)
    engine_temp_c: float = Field(ge=-50, le=200)
    

TelemetryReading = Annotated[
    Union[GpsReading, EngineReading], Field(discriminator="kind")
]

https://claude.ai/chat/926c4567-67c0-4103-b989-f0c3cedeaa03#:~:text=%23%20%CE%A6%CF%84%CE%B9%CE%AC%CF%87%CE%BD%CE%B5%CF%84%CE%B1%CE%B9%20%CE%BC%CE%AF%CE%B1%20%CF%86%CE%BF%CF%81%CE%AC%20%CF%83%CF%84%CE%BF%20import%3A%20%CE%BF%20TypeAdapter%20%CE%BA%CE%AC%CE%BD%CE%B5%CE%B9%20compile%20%CF%84%CE%BF%CE%BD%20validator%2C%0A%23%20%CE%BA%CE%B1%CE%B9%20%CF%87%CF%84%CE%AF%CE%B6%CE%BF%CE%BD%CF%84%CE%AC%CF%82%20%CF%84%CE%BF%CE%BD%20%CF%83%CE%B5%20%CE%BA%CE%AC%CE%B8%CE%B5%20%CE%BC%CE%AE%CE%BD%CF%85%CE%BC%CE%B1%20%CE%B8%CE%B1%20%CF%80%CE%BB%CE%AE%CF%81%CF%89%CE%BD%CE%B5%CF%82%20%CE%B1%CF%85%CF%84%CF%8C%20%CF%84%CE%BF%20%CE%BA%CF%8C%CF%83%CF%84%CE%BF%CF%82%20%CE%B1%CE%BD%CE%AC%20%CE%BC%CE%AE%CE%BD%CF%85%CE%BC%CE%B1.%0ATELEMETRY%20%3D%20TypeAdapter(TelemetryReading)
class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class EfficiencyReading(BaseModel):
    """Παράγωγο μέγεθος: συνδυάζει gps + engine, δύο ξεχωριστά topics.

    Δημοσιεύεται πίσω στον broker σε δικό του topic, ώστε άλλοι
    καταναλωτές να το χρησιμοποιούν χωρίς να ξέρουν πώς υπολογίστηκε.
    """

    vessel_id: str
    # Κόμβοι ανά 1000 στροφές: πόση κίνηση παίρνεις για δεδομένη ισχύ.
    knots_per_1000rpm: float = Field(ge=0)
    speed_knots: float = Field(ge=0)
    rpm: int = Field(ge=0)
    # Ποσοστιαία απόκλιση από τη γραμμή βάσης· αρνητικό = χειρότερα.
    deviation_pct: Optional[float] = None
    baseline: Optional[float] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Alert(BaseModel):
    vessel_id: str
    severity: AlertSeverity