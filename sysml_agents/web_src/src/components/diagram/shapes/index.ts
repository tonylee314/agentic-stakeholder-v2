// Registers the shapes of the diagram types that are drawn. A diagram type adds its own file here and one line below.
import { actionShape, decisionShape, finalShape, forkShape, initialShape, stateShape } from "./action"
import { blockShape, partShape } from "./block"
import { constraintShape, parameterShape } from "./constraint"
import { lifelineShape } from "./lifeline"
import { noteShape } from "./note"
import { packageShape } from "./package"
import { portShape } from "./port"
import { registerShape } from "./registry"
import { requirementShape } from "./requirement"
import { actorShape, subjectShape, useCaseShape } from "./usecase"

registerShape("block", blockShape, true)
registerShape("part", partShape)
registerShape("port", portShape)
registerShape("package", packageShape)
registerShape("note", noteShape)
registerShape("value", blockShape)
registerShape("action", actionShape)
registerShape("state", stateShape)
registerShape("initial", initialShape)
registerShape("final", finalShape)
registerShape("decision", decisionShape)
registerShape("fork", forkShape)
registerShape("requirement", requirementShape)
registerShape("usecase", useCaseShape)
registerShape("actor", actorShape)
registerShape("subject", subjectShape)
registerShape("constraint", constraintShape)
registerShape("parameter", parameterShape)
registerShape("lifeline", lifelineShape)

export { getShape, hasShape, isPortShape, registerShape } from "./registry"
export type { Measured, Side, ShapeDef, ShapeRenderProps } from "./registry"
