import itertools
import math
import random
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterator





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

    
