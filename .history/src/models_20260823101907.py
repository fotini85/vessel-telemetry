from enum import Enum
from pydantic import BaseModel


class KindOfMeasure(str, Enum):
    GPS = "gps"
    ENGINE = "engine"


class GpsData(BaseModel):
    vessel_id: str
    lattitude:float = Field(ge=-90, le=90)