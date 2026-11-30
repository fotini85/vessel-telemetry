"""Προφίλ ταξιδιού: elapsed seconds -> εντελλόμενοι κόμβοι."""
from bisect import bisect_right
from typing import Iterable, List, Sequence, Tuple




class Constant:
    def __init__(self, speed_knots:float) -> None:
        if speed_knots < 0: 
            raise ValueError(f"speed musst be >=0, got {speed_knots}")
        self.speed_knots = speed_knots

    def __call__(self, elapsed_s: float) -> float:  
        return self.speed_knots  
    
    def __repr__(self) -> str:
        return f"constant({self.speed_knots} kn)"


class Schedule:
    def __init__(self, )