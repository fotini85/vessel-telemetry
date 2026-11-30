"""
Τυπωμένα data models. Κάθε μήνυμα που περνάει μέσα από το σύστημα
έχει σαφές, validated σχήμα — όχι γυμνά dicts.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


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
    ...

class EngineReading(Reading):
    ...
class GpsReading(BaseModel):
    vessel_id: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_knots: float = Field(ge=0)
    heading_deg: float = Field(ge=0, lt=360)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    seq: int = Field(ge=0)


class EngineReading(BaseModel):
    vessel_id: str
    rpm: int = Field(ge=0)
    fuel_level_pct: float = Field(ge=0, le=100)
    engine_temp_c: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    seq: int = Field(ge=0)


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