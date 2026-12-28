"""The three former preset skaters (Mira, Ines, Rin), kept as stable test fixtures.
The game itself generates skaters (skaterrpg/recruitment.py)."""

from pathlib import Path

from skaterrpg.data_loader import load_skaters as _load

FIXTURE = Path(__file__).parent / "fixtures" / "skaters.json"


def load_skaters():
    return _load(FIXTURE)


def load_skater(index=0):
    return load_skaters()[index]
