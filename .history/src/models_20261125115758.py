from enum import Enum
from datetime import datetime, timezone


from pydantic import BaseModel, Field



class KindOfMeasure(str, Enum):
    GPS = "gps"
    ENGINE = "engine"


class GpsData(BaseModel):
    vessel_id: str
    lattitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_knots: float = Field(ge=0)
    heading_deg: float = Field(ge=0, lt=360)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


    seq: int = Field(ge=0)


class  EngineData(BaseModel): 
    vessel_id: str
    rpm: int = Field(ge=0) 
    fuel_level: float = Field(ge=0, le= 110)
    fuel_temperature: float
    timestamp: datetime =Field(default_factory=lambda: datetime.now(timezone.utc))


    seq: int = Field(ge=0)


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"

class Alert(BaseModel):
    vessel_id : str 
    severity : AlertSeverity
    message : str
    triggered_time: datetime = Field(default_factory=lambda:datetime.now(timezone.utc))       
                              
class ConsuptionMetrics(EngineData) :
    fuel_consume : floata
