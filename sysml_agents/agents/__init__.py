"""The four pillar agents, in display order."""
from .requirements import SPEC as REQUIREMENTS
from .structure import SPEC as STRUCTURE
from .behavior import SPEC as BEHAVIOR
from .packages import SPEC as PACKAGES

PILLAR_SPECS = {s.name: s for s in (REQUIREMENTS, STRUCTURE, BEHAVIOR, PACKAGES)}
