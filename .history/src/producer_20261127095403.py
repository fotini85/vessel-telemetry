import random
from datetime import datetime
from typing import Callable


class GpsStream:
    def __init__(
        self,
        vessel_id: str,
        *,
        lat: float,
        lon: float,
        speed_knots: float,
        heading_deg: float,
        now: Callable[[], datetime],
        rng: random.Random,
        heading_jitter_deg: float = 2.0,
        speed_jitter_knots: float = 0.4,
    )->None:
       self._id = id
       self._lat = lat
       self._lon = lon
       self._speed_knots = speed_knots
       self._heading_deg = heading_deg % 360
       self._now = now
       self._rng = rng
       self._heading_jitter = heading_jitter_deg
       self._speed_jitter = speed_jitter_knots


      #το seq του GPS και το seq της μηχανής
      # είναι ανεξάρτητοι μετρητές, όπως απαιτεί ο _check_sequence.
       self._seq = itertools.count()
    # Ο χρόνος του προηγούμενου βήματος, για να προκύψει η μετακίνηση
        # από τον ΠΡΑΓΜΑΤΙΚΟ χρόνο που πέρασε και όχι από υποθετικό
        # interval: αν ο scheduler αργήσει, το πλοίο έχει προχωρήσει
        # περισσότερο, και το ίχνος μένει συνεπές.
       self._last_at: Optional[datetime] = None