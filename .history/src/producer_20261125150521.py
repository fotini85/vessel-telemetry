from __future__ import annotations


class GPSSimulator:
    
    def __init__(
        self,
         vessel_id
        *,
        lat,
        lon,
        speed_knots,
        heading_deg,
        now: Callable[[], datetime],
        rng: Random.Random,
        ):

    
