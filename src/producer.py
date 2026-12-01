"""Προσομοιωτής στίγματος GPS: παράγει GpsReading με ρεαλιστική δυναμική."""

import random
import time
from datetime import datetime, timedelta, timezone
from math import cos, radians, sin, sqrt
from typing import Callable, Iterator, Optional

from .models import GpsReading

NM_PER_DEGREE = 60.0          # ναυτικό μίλι = 1 λεπτό μεσημβρινού τόξου
MAX_ABS_LATITUDE = 89.9       # πιο ψηλά, το cos(φ) στον παρονομαστή του μήκους εκρήγνυται
MAX_STEP_SECONDS = 10.0       # φράγμα ευστάθειας: με dt/τ > 1 το σύστημα ταλαντώνεται
SPEED_TAU_SECONDS = 120.0     # η ταχύτητα επανέρχεται στην εντολή σε ~2 λεπτά
HEADING_TAU_SECONDS = 60.0    # η πορεία σε ~1 λεπτό
STEERING_SPEED_KNOTS = 4.0    # κάτω από αυτό το πηδάλιο δεν πιάνει νερό
SPEED_SIGMA_KNOTS = 0.6       # πλάτος ισορροπίας ταχύτητας
HEADING_SIGMA_DEG = 2.0       # πλάτος ισορροπίας πορείας
METERS_PER_NM = 1852.0        # εξ ορισμού
GPS_POSITION_SIGMA_M = 3.0    # θόρυβος δέκτη, ΟΧΙ διεργασίας


class MonotonicClock:
    """Ημερομηνία χτισμένη από διάρκειες: μία ανάγνωση wall clock, μετά μόνο monotonic."""

    def __init__(
        self,
        *,
        wall: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._wall0 = wall()
        self._mono0 = monotonic()
        self._monotonic = monotonic

    def __call__(self) -> datetime:
        return self._wall0 + timedelta(seconds=self._monotonic() - self._mono0)

    def __repr__(self) -> str:
        return f"MonotonicClock(epoch={self._wall0.isoformat()})"


class GpsStream:
    """Ατέρμων iterator GpsReading. Κάθε κλήση προχωρά τη φυσική όσο πέρασε."""

    def __init__(
        self,
        vessel_id: str,
        *,
        profile: Callable[[float], float],
        latitude: float,
        longitude: float,
        heading_deg: float,
        clock: Optional[MonotonicClock] = None,
        seed: Optional[int] = None,
        speed_sigma_knots: float = SPEED_SIGMA_KNOTS,
        heading_sigma_deg: float = HEADING_SIGMA_DEG,
        position_sigma_m: float = GPS_POSITION_SIGMA_M,
    ) -> None:
        if speed_sigma_knots < 0 or heading_sigma_deg < 0 or position_sigma_m < 0:
            raise ValueError("sigma must be >= 0")
        
        self._vessel_id = vessel_id
        self._profile = profile
        # or, όχι default argument: default θα έφτιαχνε ΕΝΑ ρολόι για όλα τα instances
        self._clock = clock or MonotonicClock()
        self._rng = random.Random(seed)
        self._speed_sigma = speed_sigma_knots
        self._heading_sigma = heading_sigma_deg
        self._position_sigma_m = position_sigma_m

        self._latitude = latitude
        self._longitude = longitude
        self._heading = heading_deg % 360.0
        self._target_heading = heading_deg % 360.0   # η ρούμπα που κρατά
        self._speed = 0.0                            # ξεκινά σταματημένο
        self._target_speed = 0.0

        self._seq = 0
        self._epoch: Optional[datetime] = None       # η στιγμή του πρώτου reading
        self._last_at: Optional[datetime] = None     # για τον υπολογισμό dt

    def __iter__(self) -> Iterator[GpsReading]:
        return self

    def __next__(self) -> GpsReading:
        # Μία ανάγνωση ρολογιού, τρεις χρήσεις: dt, elapsed, measured_at.
        at = self._clock()
        dt = 0.0 if self._last_at is None else (at - self._last_at).total_seconds()
        self._last_at = at

        reported_lat, reported_lon = self._reported_position()
        self._update_target(at)
        self._advance(min(dt, MAX_STEP_SECONDS))

        reading = GpsReading(
            vessel_id=self._vessel_id,
            seq=self._seq,
            measured_at=at,
            latitude=round(reported_lat, 6),
            longitude=round(reported_lon, 6),
            speed_knots=round(self._speed, 2),
            # Το % μετά το round: round(359.97, 1) == 360.0 και το πεδίο έχει lt=360
            heading_deg=round(self._heading, 1) % 360.0,
        )
        self._seq += 1
        return reading

    def _update_target(self, at: datetime) -> None:
        """Διαβάζει την εντολή για τη στιγμή `at`. Το ταξίδι ξεκινά στην πρώτη κλήση."""
        if self._epoch is None:
            self._epoch = at
        self._target_speed = max(0.0, self._profile((at - self._epoch).total_seconds()))

    def _advance(self, dt: float) -> None:
        if dt <= 0.0:
            return
        # Η επαναφορά κλιμακώνεται με dt, ο θόρυβος με √dt: οι διασπορές
        # προσθέτονται, όχι οι αποκλίσεις.
        root_dt = sqrt(dt)

        # Ταχύτητα: επαναφορά προς την εντολή + θόρυβος.
        # Το sigma που δίνεται είναι το πλάτος ΙΣΟΡΡΟΠΙΑΣ, άρα αντιστρέφουμε
        # το σ_eq = σ_rate · √(τ/2) για να βρούμε τον συντελεστή θορύβου.
        speed_rate = self._speed_sigma / sqrt(SPEED_TAU_SECONDS / 2.0)
        self._speed += (self._target_speed - self._speed) * (dt / SPEED_TAU_SECONDS)
        self._speed += self._rng.gauss(0.0, speed_rate) * root_dt
        # Ανακλαστικός τοίχος: μεροληπτεί +0.47 kn όταν η εντολή είναι 0,
        # +0.015 kn στους 4 και πάνω. Μετρημένο.
        self._speed = max(0.0, self._speed)

        # Όσο πιο αργά, τόσο λιγότερο πιάνει το πηδάλιο.
        authority = min(1.0, self._speed / STEERING_SPEED_KNOTS)

        # Πορεία: συντομότερο τόξο προς τη ρούμπα. Το authority μπαίνει ΜΟΝΟ
        # στην επαναφορά -- τα κύματα σπρώχνουν το ίδιο, η απάντηση αδυνατίζει.
        gap = (self._target_heading - self._heading + 180.0) % 360.0 - 180.0
        heading_rate = self._heading_sigma / sqrt(HEADING_TAU_SECONDS / 2.0)
        self._heading += gap * (dt / HEADING_TAU_SECONDS) * authority
        self._heading += self._rng.gauss(0.0, heading_rate) * root_dt
        self._heading %= 360.0

        # Θέση. cos στο πλάτος, sin στο μήκος: η πορεία μετριέται από τον
        # βορρά δεξιόστροφα, ανάποδα από τη μαθηματική σύμβαση.
        distance_nm = self._speed * (dt / 3600.0)
        heading_rad = radians(self._heading)
        self._latitude += distance_nm * cos(heading_rad) / NM_PER_DEGREE
        # Clamp ΠΡΙΝ μπει στον παρονομαστή: με 90.3° το cos γίνεται αρνητικό.
        self._latitude = max(-MAX_ABS_LATITUDE, min(MAX_ABS_LATITUDE, self._latitude))
        self._longitude += distance_nm * sin(heading_rad) / (
            NM_PER_DEGREE * cos(radians(self._latitude))
        )
        # Αντιμεσημβρινός: 179.8 + 0.5 -> -179.7, αλλιώς η pydantic το απορρίπτει.
        self._longitude = (self._longitude + 180.0) % 360.0 - 180.0

    def _reported_position(self) -> Tuple[float, float]:
        """Η θέση όπως τη βλέπει ο δέκτης. Δεν αγγίζει την κατάσταση."""
        if not self._position_sigma_m:
            return self._latitude, self._longitude

        sigma_deg = self._position_sigma_m / METERS_PER_NM / NM_PER_DEGREE
        lat = self._latitude + self._rng.gauss(0.0, sigma_deg)
        # Μία μοίρα μήκους είναι 60·cos(φ) μίλια, άρα τα ίδια μέτρα
        # είναι περισσότερες μοίρες. Ξεχωριστή κλήση gauss: τα σφάλματα
        # βορρά-νότου και ανατολής-δύσης είναι ανεξάρτητα.
        lon = self._longitude + self._rng.gauss(
            0.0, sigma_deg / cos(radians(self._latitude))
        )
        # Ο θόρυβος μπορεί να περάσει τον αντιμεσημβρινό μόνος του.
        return lat, (lon + 180.0) % 360.0 - 180.0    