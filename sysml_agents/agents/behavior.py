"""Behavior pillar: use cases, activities (actions), state machines, sequences."""
from .base import PillarSpec

SPEC = PillarSpec(
    name="behavior",
    title="Behavior (use cases, activities, state machines, sequences)",
    focus=("who uses the system and for what (use cases, actors); the activity flow of "
           "actions and their order; state machines with their triggers, guards and "
           "safety-relevant transitions; message sequences. Tell the operational story of "
           "the SOI from start to finish."),
    details_schema="""{
    "scenario": [ {"step": 1, "text": "what happens in operation", "ids": ["<id>"]} ],
    "modes": [ {"id": "<state id>", "entered_when": "trigger/guard in plain words"} ],
    "actors": ["<actor id>"]
  }""",
    required_details=["scenario"],
)
