> Rendered by the code (`python run_sysml.py report examples/milk_frother.sysml --role all --mock`) on the mock backend, so the notes marked *written by the model* are mock text.

# Final Report: milk frother model for the project manager

milk_frother.sysml · source a4758a452d98 · report 2026-11-16 · Built from the model file; notes marked *written by the model* were fact-checked.

## 1. Executive summary and model organization

*Mock summary for the pm reader: this report comes from the model file.* (written by the model)

This report summarizes the model of the milk frother (MilkFrother), written in SysML v2 text in the file milk_frother.sysml. The model defines four requirements, four main parts, three links between those parts, four operating modes and two equations. It fills in 1 of 11 design values, so it cannot show whether any requirement limit is met.

Figure 1 shows the five packages of the model and the number of elements in each: requirements, structure, engineering analysis (Parametrics), behavior and traceability.

*Figure 1. How the model is organized into packages (package diagram).*

*Mock note: read the summary section.* (written by the model)

## 2. Requirements and traceability

The model holds four requirements. 3 of 4 are linked to a design element by a satisfy link, and 1 of 4 has a verification case. Figure 2 shows each requirement with the design element linked to it and the check planned for it.

*Figure 2. Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram).*

The froth quality requirement (frothQuality) states: “Milk shall be frothed to at least double its volume.” Its limit, the minimum volume ratio (minVolumeRatio), is 2.0. In the model, it is linked by a satisfy link to the milk frother (MilkFrother) as a whole and verified by the froth test (FrothTest). The cycle time requirement (cycleTime) requires: “A full frothing cycle shall complete within 120 s.” Its limit, the maximum cycle time (maxCycleTime), is 120.0. It is also assigned to the milk frother as a whole, but no verification case checks it.

According to the surface temperature requirement (surfaceTemp), “Outer surface temperature shall stay below 45 C for safe handling.” Its limit, the maximum surface temperature (maxSurfaceTemp), is 45.0. The model assigns it to the lid, but no verification case checks it. Finally, the ease of cleaning requirement (cleanability) states: “The jug and whisk shall be removable for washing.” No design element is linked to it, and no verification case checks it. Its text names the jug and the whisk, but the model links neither part to it.

The model records which verification case checks a requirement, not the result of that check, so this report cannot say whether any requirement is met.

*Mock note: read the requirements section.* (written by the model)

## 3. Operational context and stakeholder needs

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). The model describes the use case 'make frothed milk' as “The user prepares hot frothed milk for a drink.” The only port not connected inside the model is the mains power inlet (mainsIn) on the power base (base); the model does not show what it connects to outside the milk frother. The model does not name stakeholders or record stakeholder needs apart from the requirements. Figure 3 shows the milk frother, the people who use it and their goals.

*Figure 3. The milk frother, its users and their goals (context and use case diagram).*

*Mock note: read the context section.* (written by the model)

## 4. System structure and interfaces

The milk frother (MilkFrother) is made of four main parts: the power base (base), the jug, the whisk and the lid. The power base passes heat flow (heatFlow) to the jug through the heating interface (heating). It also passes drive torque (torque) to the whisk. Milk flows from the jug to the whisk. 4 of 5 ports are connected; the open one is the mains power inlet (mainsIn) on the power base. Figure 4 shows the parts and what passes between them.

*Figure 4. What passes between the parts of the milk frother.*

*Mock note: read the structure section.* (written by the model)

## 5. System behavior

The frothing procedure (Froth) lists four steps in order: fill the jug (fillJug), select a mode (selectMode), heat and spin (heatAndSpin) and serve. The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown'. It starts in 'off' and returns there from 'cooldown' without a trigger and from 'heating' on overheating (OverTemp). The model does not assign the steps or the modes to any part. Figure 5 shows the steps in order.

*Figure 5. Steps of the frothing procedure in order (activity diagram).*

*Mock note: read the behavior section.* (written by the model)

## 6. Parametric analysis and trade studies

The model contains two equations: the heating energy balance (HeatingEnergy) and the foam ratio formula (FoamRatio). Only the foam ratio formula is tied to a design value: the foam ratio (foamRatio), which has no value in the model.

The model holds no analysis cases, so it records no simulation results or trade studies, and it cannot show whether the design meets its targets. Figure 6 shows the equations and the design value they are tied to.

*Figure 6. Equations in the model and the design values they are tied to (parametric diagram).*

*Mock note: read the analysis section.* (written by the model)

## 7. Open points and next steps

Points to raise with the systems engineer, in the order of the model's gap ranking:

- Link the ease of cleaning requirement (cleanability) to a design element, or record why none applies.
- Add a verification case for the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp).
- Connect the mains power inlet (mainsIn) on the power base (base), or state what it connects to outside the milk frother.
- Tie the inputs of the heat balance (heatBalance) and the foam calculation (foam) to design values.
- Assign the frothing procedure (Froth) and the frother mode (FrotherStates) to the parts that carry them out.
- Fill in the empty design values (10 of 11 have no value).

These are gaps in the model, not a risk assessment.

The model does not hold planning data: it states no schedule, costs, risk ratings, work breakdown structure or interface approval status. Trends would need a second version of the model. It also has no stated mass properties or margins. Appendix table C lists these items.

Questions to put to the systems engineer: (written by the model)

- *Mock question: what closes the first gap?*
- *Mock question: what does the model leave open?*

## Reference appendix

### Table A. Requirements at a glance

| Requirement | What it asks | Limit | Linked design element | Verification case |
|---|---|---|---|---|
| froth quality (frothQuality) | Milk shall be frothed to at least double its volume. | minimum volume ratio (minVolumeRatio) = 2.0 | milk frother (MilkFrother), whole system | froth test (FrothTest) |
| cycle time (cycleTime) | A full frothing cycle shall complete within 120 s. | maximum cycle time (maxCycleTime) = 120.0 | milk frother (MilkFrother), whole system | none |
| surface temperature (surfaceTemp) | Outer surface temperature shall stay below 45 C for safe handling. | maximum surface temperature (maxSurfaceTemp) = 45.0 | lid | none |
| ease of cleaning (cleanability) | The jug and whisk shall be removable for washing. | none | none | none |

### Table B. Open points in the model

| # | What is open | Why it matters |
|---|---|---|
| 1 | The ease of cleaning requirement (cleanability) has no design element. | A requirement with no design element has nothing accountable for it. |
| 2 | The cycle time requirement (cycleTime) has no verification case. | A requirement with no verification case has no planned evidence. |
| 3 | The surface temperature requirement (surfaceTemp) has no verification case. | A requirement with no verification case has no planned evidence. |
| 4 | The mains power inlet (mainsIn) on the power base (base) is never connected. | An open port blocks integration. |
| 5 | The inputs heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT) of the heat balance (heatBalance) are not tied to design values. | Unbound analysis inputs block sizing. |
| 6 | The inputs rotational speed (rpm) and frothing time (time) of the foam calculation (foam) are not tied to design values. | Unbound analysis inputs block sizing. |
| 7 | No step or mode is assigned to a part: frothing procedure (Froth), frother mode (FrotherStates). | Behavior that no part carries has no accountable owner. |
| 8 | 10 of 11 design values are empty. | Missing values are the most numerous and least specific gaps. |

### Table C. What the model does not hold

| Item | In the model? |
|---|---|
| Mass properties | partly: only as an equation input (mass of milk heated) |
| Margins | not found |
| Schedule | not in the model |
| Costs | not in the model |
| Risk ratings | not in the model |
| Work breakdown structure | not in the model; the part tree is not one |
| Trends | needs a second version of the model |
| Interface approval status | not in the model; 10 of 11 design values are empty |

### Table D. Terms and plain names used in this report

| Term | Meaning |
|---|---|
| package | a package is a folder that groups model elements |
| requirement | a requirement is a statement the system shall meet |
| satisfy link | a satisfy link names the design element meant to meet a requirement |
| verification case | a verification case is a planned check that a requirement is met |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
| port | a port is a named point on a part's boundary where something crosses |
| part | a part is one component inside the system |
| operating mode | an operating mode is a state the system can be in |

| Plain name | Technical name | Kind | Source of the plain name |
|---|---|---|---|
| milk frother | MilkFrother | system (part definition) | researcher |
| requirements | Requirements | package | researcher |
| structure | Structure | package | researcher |
| engineering analysis | Parametrics | package | researcher |
| behavior | Behavior | package | researcher |
| traceability | Traceability | package | researcher |
| froth quality | frothQuality | requirement | researcher |
| minimum volume ratio | minVolumeRatio | attribute | researcher |
| froth test | FrothTest | verification case | researcher |
| cycle time | cycleTime (in Requirements) | requirement | researcher |
| maximum cycle time | maxCycleTime | attribute | researcher |
| surface temperature | surfaceTemp (in Requirements) | requirement | researcher |
| maximum surface temperature | maxSurfaceTemp | attribute | researcher |
| lid | Lid | part definition | researcher |
| ease of cleaning | cleanability | requirement | researcher |
| jug | jug | part | researcher |
| whisk | whisk | part | researcher |
| user | User | actor | researcher |
| make frothed milk | MakeFrothedMilk | use case | researcher |
| clean the frother | CleanFrother | use case | researcher |
| mains power inlet | mainsIn | port | researcher |
| power base | base | part | researcher |
| lid | lid | part | researcher |
| heat flow | heatFlow | attribute | researcher |
| heating interface | heating (in MilkFrother) | interface | researcher |
| drive torque | torque | attribute | researcher |
| milk | Milk | item | researcher |
| frothing procedure | Froth | activity | researcher |
| fill the jug | fillJug | action | researcher |
| select a mode | selectMode | action | researcher |
| heat and spin | heatAndSpin | action | researcher |
| serve | serve | action | researcher |
| frother mode | FrotherStates | state machine | researcher |
| off | off | operating mode | researcher |
| heating | heating (in FrotherStates) | operating mode | researcher |
| frothing | frothing | operating mode | researcher |
| cooldown | cooldown | operating mode | researcher |
| overheating | OverTemp | trigger event | researcher |
| heating energy balance | HeatingEnergy | constraint | researcher |
| foam ratio formula | FoamRatio | calculation | researcher |
| foam ratio | foamRatio | attribute | researcher |
| heat balance | heatBalance | constraint use | researcher |
| foam calculation | foam | calculation use | researcher |
| heating power | power | attribute | researcher |
| heating time | time (in HeatingEnergy) | attribute | researcher |
| mass of milk heated | mass | attribute | researcher |
| temperature rise | deltaT | attribute | researcher |
| rotational speed | rpm (in FoamRatio) | attribute | researcher |
| frothing time | time (in FoamRatio) | attribute | researcher |
| supply voltage | voltage | attribute | researcher |
| milk volume | volume | attribute | researcher |
| milk temperature | temperature | attribute | researcher |
| target temperature | targetTemp | attribute | researcher |
| whisk speed | rpm (in MagneticWhisk) | attribute | researcher |
| frother cycle time | cycleTime (in MilkFrother) | attribute | researcher |
| frother surface temperature | surfaceTemp (in MilkFrother) | attribute | researcher |

### Table E. About this report

| Item | Detail |
|---|---|
| Model file | milk_frother.sysml (SysML v2 text), source a4758a452d98 |
| Built from | the parser, with no model call, for every count, list, figure and table |
| Analysis checks passed | 4 of 4 (requirements, structure, behavior and packages) |
| Parser warnings | 0 |
| Plain names | 56 set by the researcher, 0 proposed by the model, 0 split from the technical name |
| Text written by the model | ten notes, marked "written by the model"; fact check: 8 of 8 claims supported |
