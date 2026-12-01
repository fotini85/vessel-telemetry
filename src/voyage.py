"""Προφίλ ταχύτητας ταξιδιού: callable objects που δίνουν κόμβους ανά χρόνο."""

from bisect import bisect_right
from typing import Iterable, List, Sequence, Tuple


class Constant:
    """Σταθερή εντολή ταχύτητας για όλο το ταξίδι."""

    def __init__(self, speed_knots: float) -> None:
        if speed_knots < 0:
            raise ValueError(f"speed_knots must be >= 0, got {speed_knots}")
        self.speed_knots = speed_knots

    def __call__(self, elapsed_s: float) -> float:
        return self.speed_knots

    def __repr__(self) -> str:
        return f"Constant({self.speed_knots} kn)"


class Schedule:
    """Πίνακας (στιγμή, ταχύτητα). Η κλήση επιστρέφει την εντολή που ισχύει."""

    def __init__(self, speed_time_slots: Iterable[Tuple[float, float]]) -> None:
        # Ρητό key: το σκέτο sorted() συγκρίνει tuples λεξικογραφικά, δηλαδή
        # θα έμπαινε και η ταχύτητα στη σύγκριση όταν οι στιγμές ισοβαθμούν.
        ordered: List[Tuple[float, float]] = sorted(speed_time_slots, key=lambda s: s[0])
        if not ordered:
            raise ValueError("voyage profile needs at least one point")
        if any(s < 0 for _, s in ordered):
            raise ValueError("speed_knots must be >= 0")

        self._at: List[float] = [t for t, _ in ordered]
        # Δύο εντολές την ίδια στιγμή δεν είναι ταξίδι -- λάθος του καλούντος.
        for earlier, later in zip(self._at, self._at[1:]):
            if earlier == later:
                raise ValueError(f"duplicate timestamp in voyage profile: {earlier}")
        self._speeds: List[float] = [s for _, s in ordered]

    @classmethod
    def from_legs(cls, segments: Sequence[Tuple[float, float]]) -> "Schedule":
        """(κόμβοι, διάρκεια) -> Schedule. Η τελευταία διάρκεια αγνοείται."""
        if not segments:
            raise ValueError("voyage profile needs at least one leg")
        if any(d <= 0 for _, d in segments):
            raise ValueError("leg duration must be > 0")

        points, at_s = [], 0.0
        for speed, duration_s in segments:
            points.append((at_s, speed))
            at_s += duration_s
        return cls(points)

    def __call__(self, elapsed_s: float) -> float:
        # bisect_right δίνει τη θέση της πρώτης στιγμής ΜΕΤΑ το elapsed,
        # άρα η ισχύουσα είναι η προηγούμενη. Το max(0, ...) υλοποιεί τον
        # κανόνα «πριν την πρώτη στιγμή ισχύει η πρώτη ταχύτητα».
        i = max(0, bisect_right(self._at, elapsed_s) - 1)
        return self._speeds[i]

    def __repr__(self) -> str:
        legs = ", ".join(f"{t:g}s:{s:g}kn" for t, s in zip(self._at, self._speeds))
        return f"Schedule({legs})"