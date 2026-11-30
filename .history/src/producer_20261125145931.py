from __future__ import annotations


class TelemetrySimulator:
    
    def __init__(
        self,
        *,
        vessel_id: str = "VESSEL_001",
        start_lat: float = 37.9838,
        start_lon: float = 23.7275,
        start_speed_knots: float = 12.0,
        start_heading_deg: float = 90,
        start_fuel_tmp: float = 100.0) -> None:
    
