"""The five levels a setting or membership can live at, from widest to narrowest."""

from enum import IntEnum


class Level(IntEnum):
    """Ordered widest first: a lower number is a higher authority."""

    PLATFORM = 0  # Rasikh's own defaults; set in code, never by a customer
    NATION = 1  # a national authority (in Qatar, the ministry)
    REGION = 2  # a region or a group of schools
    SCHOOL = 3
    CLASS = 4

    @property
    def is_authority(self) -> bool:
        return self in (Level.NATION, Level.REGION)


AUTHORITY_LEVELS = frozenset({Level.NATION, Level.REGION})
