"""Requirements pillar: what the system must do, and how that is traced."""
from .base import PillarSpec

SPEC = PillarSpec(
    name="requirements",
    title="Requirements",
    focus=("requirement definitions and usages, their subjects, numeric limits and "
           "constraints, satisfy and verify traceability, verification cases, stakeholders "
           "and concerns. Flag requirements that nothing satisfies or verifies, and vague or "
           "untestable wording."),
    details_schema="""{
    "trace": [ {"requirement": "<id>", "satisfied_by": ["<id>"], "verified_by": ["<id>"],
                "status": "satisfied|partial|unsatisfied|unverified", "limit": "measurable criterion or empty"} ],
    "themes": ["short theme names grouping the requirements, e.g. performance, safety"]
  }""",
    required_details=["trace"],
)
