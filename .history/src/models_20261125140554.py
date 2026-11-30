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

# Φτιάχνεται μία φορά στο import: ο TypeAdapter κάνει compile τον validator,
# και χτίζοντάς τον σε κάθε μήνυμα θα πλήρωνες αυτό το κόστος ανά μήνυμα.
TELEMETRY = TypeAdapter(TelemetryReading)

class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class EfficiencyReading(BaseModel):
    """Παράγωγο μέγεθος: συνδυάζει gps + engine, δύο ξεχωριστά topics.

    Δημοσιεύεται πίσω στον broker σε δικό του topic, ώστε άλλοι
    καταναλωτές να το χρησιμοποιούν χωρίς να ξέρουν πώς υπολογίστηκε.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    vessel_id: str = Field(min_length=3, max_length=32)

    # Κόμβοι ανά 1000 στροφές: πόση κίνηση παίρνεις για δεδομένη ισχύ.
    knots_per_1000rpm: float = Field(ge=0)

    # Οι είσοδοι που το παρήγαγαν, ώστε ο αριθμός να είναι ελέγξιμος.
    speed_knots: float = Field(ge=0)
    rpm: int = Field(ge=0)
    gps_seq: int = Field(ge=0)
    engine_seq: int = Field(ge=0)
    speed_knots: float = Field(ge=0)
    rpm: int = Field(ge=0)
    # Ποσοστιαία απόκλιση από τη γραμμή βάσης· αρνητικό = χειρότερα.
    deviation_pct: Optional[float] = None
    baseline: Optional[float] = None
    measured_at : datetime


class AlertKind(str, Enum):
    LATENCY = "latency"
    CLOCK_SKEW = "clock_skew"
    SEQUENCE_GAP = "sequence_gap"
    SPEED_DROP = "speed_drop"
    LOW_FUEL = "low_fuel"
    EFFICIENCY_DROP = "efficiency_drop"


class Alert(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vessel_id: str = Field(min_length=3, max_length=32)
    kind: AlertKind                       
    severity: AlertSeverity
    message: str = Field(max_length=500)  
    triggered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))