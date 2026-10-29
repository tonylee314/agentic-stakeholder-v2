"""Structure pillar: block definitions (BDD), assembly and interfaces (IBD),
and parametrics, which the SysML diagram taxonomy derives from the IBD."""
from .base import PillarSpec

SPEC = PillarSpec(
    name="structure",
    title="Structure (blocks, internal structure and parametrics)",
    focus=("identify the system of interest (SOI); its decomposition into parts; ports, "
           "interfaces, connections and item flows between parts (what physically or "
           "logically passes across each interface); key attributes; and parametric "
           "constraints/calculations, explaining each equation in engineering terms."),
    details_schema="""{
    "soi": "<id of the part def that is the system of interest>",
    "decomposition": [ {"parent": "<id>", "children": ["<id>"]} ],
    "interfaces": [ {"id": "<connection/interface/port id>", "between": ["<id>", "<id>"],
                     "carries": "what flows: power, torque, heat, data, material"} ],
    "parametrics": [ {"id": "<constraint or calc id>", "equation": "as written",
                      "meaning": "plain-language meaning and which design variables it trades off"} ]
  }""",
    required_details=["soi", "decomposition"],
)
