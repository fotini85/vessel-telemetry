"""
Τυπωμένα data models. Κάθε μήνυμα που περνάει μέσα από το σύστημα
έχει σαφές, validated σχήμα — όχι γυμνά dicts.
"""
from datetime import datetime
from enum import Enum
from typing import Optional, Annotated, Literal, Union

from pydantic import BaseModel, Field, ConfigDict, TypeAdapter


class TelemetryKind(str, Enum):
    GPS = "gps"
    ENGINE = "engine"


# Το ίδιο αναγνωριστικό εμφανίζεται σε τρία μοντέλα. Γραμμένο τρεις φορές,
# η μία ξεχνά το pattern και δέχεται ό,τι το καλώδιο απορρίπτει.
VesselId = Annotated[
    str, Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
]


class Reading(BaseModel):
    # frozen: ένα reading είναι γεγονός, δεν μεταβάλλεται αφού φτιαχτεί.
    model_config = ConfigDict(extra="forbid", frozen=True)

    vessel_id: VesselId
    # Αύξων αριθμός ανά πλοίο και ανά ρεύμα. Το MQTT δεν εγγυάται ούτε σειρά
    # μεταξύ topics ούτε μοναδική παράδοση (QoS 1 = at-least-once), οπότε ο
    # μόνος τρόπος να διακρίνεις «χάθηκε μήνυμα» από «άργησε» είναι ρητός
    # μετρητής στην πηγή. Είναι και το κλειδί ιδεμποτικότητας στον store.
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

    Το παράγει ο derived service διαβάζοντας buckets από τον store, όχι ο
    consumer στη διαδρομή πρόσληψης: έτσι ξαναϋπολογίζεται πάνω σε όλο το
    ιστορικό όταν αλλάξει ο τύπος, και τα καθυστερημένα readings χωράνε
    στο bucket τους. Η δημοσίευση πίσω στο MQTT είναι προαιρετική.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    vessel_id: VesselId

    # Κόμβοι ανά 1000 στροφές: πόση κίνηση παίρνεις για δεδομένη ισχύ.
    knots_per_1000rpm: float = Field(ge=0)

    # Οι είσοδοι που το παρήγαγαν, ώστε ο αριθμός να είναι ελέγξιμος.
    speed_knots: float = Field(ge=0)
    rpm: int = Field(ge=0)
    gps_seq: int = Field(ge=0)
    engine_seq: int = Field(ge=0)

    # Ποσοστιαία απόκλιση από τη γραμμή βάσης· αρνητικό = χειρότερα.
    deviation_pct: Optional[float] = None
    baseline: Optional[float] = None

    # Event time του ζεύγους = το ΠΑΛΙΟΤΕΡΟ των δύο: το παράγωγο δεν είναι
    # πιο φρέσκο από το πιο μπαγιάτικο συστατικό του.
    measured_at: datetime

    # Πόσο απέχουν στον χρόνο τα δύο readings. ΔΕΝ είναι πύλη — είναι
    # καταγραφή: δύο topics δεν συγχρονίζονται εξ ορισμού, οπότε ο
    # παραλήπτης βλέπει το νούμερο και κρίνει. Στα intervals 2s/5s το
    # φυσιολογικό είναι 0–2.5· ό,τι πάνω από αυτό είναι πληροφορία.
    pair_skew_seconds: float = Field(ge=0)


class AlertKind(str, Enum):
    LATENCY = "latency"
    CLOCK_SKEW = "clock_skew"
    SEQUENCE_GAP = "sequence_gap"
    SPEED_DROP = "speed_drop"
    LOW_FUEL = "low_fuel"
    EFFICIENCY_DROP = "efficiency_drop"


class Alert(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    vessel_id: VesselId
    kind: AlertKind
    severity: AlertSeverity
    message: str = Field(max_length=500)
    # Πότε συνέβη το γεγονός ΣΤΟ ΠΛΟΙΟ, όχι πότε το ανιχνεύσαμε. Ο derived
    # service τρέχει πάνω σε buckets και μπορεί να ξεκινήσει ώρες μετά, οπότε
    # default_factory θα σφράγιζε τη στιγμή της επεξεργασίας.
    occurred_at: datetime