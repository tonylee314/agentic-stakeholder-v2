"""Package pillar: how the model itself is organized."""
from .base import PillarSpec

SPEC = PillarSpec(
    name="packages",
    title="Package organization",
    focus=("the package hierarchy, what each package is responsible for, imports of "
           "libraries and other packages, dependencies, and how the organization helps or "
           "hinders a reader finding requirements, structure and behavior. Suggest a reading "
           "order for a newcomer."),
    details_schema="""{
    "tree": [ {"id": "<package id>", "purpose": "one sentence", "children": ["<package id>"]} ],
    "dependencies": [ {"from": "<id>", "to": "<id or library name>", "note": "why"} ],
    "reading_order": ["<package id>"]
  }""",
    required_details=["tree", "reading_order"],
)
