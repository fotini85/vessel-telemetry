import random
from typing import Callable
import time


class GPSSimulator:
    
    def __init__(
        self,
         vessel_id,
        *,
        lat,
        lon,
        speed_knots,
        heading_deg,
        now: Callable[[], datetime],
        rng: random.Random
    ):

    
