# Milk Frother System Model

*Summary of the SysML v2 model*

Prepared for the Project Manager

SysML Lens · milk_frother.sysml · Nov 27, 2026

Built from the model file.

## 1. Executive summary

The model describes the milk frother (MilkFrother), which is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. It holds four requirements: 3 of 4 are linked to a design element by a satisfy link, and 1 of 4 has a verification case. It fills in 1 of 11 design values and no attribute carries a unit, so no requirement limit can be checked against the design. The model holds no planning data: it states no schedule, costs, risk ratings, work breakdown structure or interface approval status.

The largest gaps are: no design element is linked to the ease of cleaning requirement (cleanability); no verification case checks the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp); and the mains power inlet (mainsIn) on the power base is not connected to anything inside the model. These are gaps in the model, not a risk assessment. Until these are closed, the design cannot be checked against its requirements; section 2 sets out each requirement and its links.

### Terms used in this report

| Term | Meaning |
|---|---|
| part | a part is one component inside the system |
| requirement | a requirement is a statement the system shall meet |
| satisfy link | a satisfy link names the design element meant to meet a requirement |
| verification case | a verification case is a planned check that a requirement is met |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
| port | a port is a named point on a part's boundary where something crosses |
| operating mode | an operating mode is a state the system can be in |
| package | a package is a folder that groups model elements |

## 2. Requirements and traceability

> **Key points**
>
> - Four requirements; 3 of 4 linked to a design element.
> - 1 of 4 has a verification case.
> - 3 of 4 state a limit; none can be checked against the design.

The model holds four requirements. 3 of 4 are linked to a design element by a satisfy link, and 1 of 4 has a verification case. Figure 1 shows each requirement with the design element linked to it and the check planned for it.

*Figure 1: Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram).*

The froth quality requirement (frothQuality) states: “Milk shall be frothed to at least double its volume.” Its limit, the minimum volume ratio (minVolumeRatio), is 2.0. In the model, it is linked by a satisfy link to the milk frother (MilkFrother) as a whole and verified by the froth test (FrothTest). The cycle time requirement (cycleTime) requires: “A full frothing cycle shall complete within 120 s.” Its limit, the maximum cycle time (maxCycleTime), is 120.0. It is also assigned to the milk frother as a whole, but no verification case checks it.

According to the surface temperature requirement (surfaceTemp), “Outer surface temperature shall stay below 45 C for safe handling.” Its limit, the maximum surface temperature (maxSurfaceTemp), is 45.0. The model assigns it to the lid, but no verification case checks it. Finally, the ease of cleaning requirement (cleanability) states: “The jug and whisk shall be removable for washing.” No design element is linked to it, and no verification case checks it. Its text names the jug and the whisk, but the model links neither part to it.

The model records which verification case checks a requirement, not the result of that check, so this report cannot say whether any requirement is met.

## 3. Operational context and stakeholder needs

> **Key points**
>
> - One actor and two use cases.
> - No use case is linked to an action or a mode.
> - One port not connected inside the model.
> - No stakeholders or needs recorded apart from the requirements.

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). The model describes the use case 'make frothed milk' as “The user prepares hot frothed milk for a drink.” The only port not connected inside the model is the mains power inlet (mainsIn) on the power base (base); the model does not show what it connects to outside the milk frother. The model does not name stakeholders or record stakeholder needs apart from the requirements. Figure 2 shows the milk frother, the people who use it and their goals.

*Figure 2: The milk frother, its users and their goals (context and use case diagram).*

## 4. System structure and interfaces

> **Key points**
>
> - Four main parts, six parts in all.
> - 4 of 5 ports connected; one open.
> - 1 of 11 design values filled in; no attribute has a unit.

The milk frother (MilkFrother) is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. The power base passes heat flow (heatFlow) to the jug through the heating interface (heating). It also passes drive torque (torque) to the whisk. Milk flows from the jug to the whisk. 4 of 5 ports are connected; the open one is the mains power inlet (mainsIn) on the power base. Figure 3 shows the parts and what passes between them.

*Figure 3: What passes between the parts of the milk frother.*

## 5. System behavior

> **Key points**
>
> - Four operating modes and five transitions; all reachable from the start.
> - Four steps in the main activity.
> - No step or mode is assigned to a part.

The frothing procedure (Froth) lists four steps in order: fill the jug (fillJug), select a mode (selectMode), heat and spin (heatAndSpin) and serve. The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown'. It starts in 'off' and returns there from 'cooldown' without a trigger and from 'heating' on overheating (OverTemp). The model does not assign the steps or the modes to any part. Figure 4 shows the steps in order.

*Figure 4: Steps of the frothing procedure in order (activity diagram).*

## 6. Parametric analysis and trade studies

> **Key points**
>
> - Two equations; none can be evaluated from design values.
> - None of the six equation inputs is tied to a design value.
> - No requirement limit can be checked against a design value.
> - No analysis cases, simulation results or trade studies.

The model contains two equations: the heating energy balance (HeatingEnergy) and the foam ratio formula (FoamRatio). Only the foam ratio formula is tied to a design value: the foam ratio (foamRatio), which has no value in the model.

The model holds no analysis cases, so it records no simulation results or trade studies, and it cannot show whether the design meets its targets. Figure 5 shows the equations and the design value they are tied to.

*Figure 5: Equations in the model and the design values they are tied to (parametric diagram).*

## 7. Open points and next steps

> **Key points**
>
> - No design element is linked to the ease of cleaning requirement (cleanability).
> - No verification case checks the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp).
> - The mains power inlet (mainsIn) on the power base (base, defined as PowerBase) is not connected to anything inside the model.

Points to raise with the systems engineer, in the order of the model's gap ranking:

- Link the ease of cleaning requirement to a design element, or record why none applies.
- Add a verification case for the cycle time requirement and the surface temperature requirement.
- Connect the mains power inlet on the power base, or state what it connects to outside the milk frother.
- Tie the inputs of the heat balance (heatBalance) and the foam calculation (foam) to design values.
- Assign the frothing procedure (Froth) and the frother mode (FrotherStates) to the parts that carry them out.
- Fill in the empty design values (10 of 11 have no value).

These are gaps in the model, not a risk assessment.

The model does not hold planning data: it states no schedule, costs, risk ratings, work breakdown structure or interface approval status. Trends would need a second version of the model. It also has no stated mass properties or margins. Appendix table C lists these items.

## 8. Model organization

> **Key points**
>
> - Five packages; the root imports two libraries.
> - 17 of 60 key elements have a description.

Figure 6 shows the five packages of the model and the number of elements in each: requirements, structure, engineering analysis (Parametrics), behavior and traceability.

*Figure 6: How the model is organized into packages (package diagram).*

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
| part | a part is one component inside the system |
| requirement | a requirement is a statement the system shall meet |
| satisfy link | a satisfy link names the design element meant to meet a requirement |
| verification case | a verification case is a planned check that a requirement is met |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
| port | a port is a named point on a part's boundary where something crosses |
| operating mode | an operating mode is a state the system can be in |
| package | a package is a folder that groups model elements |

| Plain name | Technical name | Kind |
|---|---|---|
| milk frother | MilkFrother | system (part definition) |
| power base | base | part |
| power base | PowerBase | part definition |
| jug | jug | part |
| whisk | whisk | part |
| magnetic whisk | MagneticWhisk | part definition |
| lid | lid | part |
| ease of cleaning | cleanability | requirement |
| cycle time | cycleTime (in Requirements) | requirement |
| surface temperature | surfaceTemp (in Requirements) | requirement |
| mains power inlet | mainsIn | port |
| froth quality | frothQuality | requirement |
| minimum volume ratio | minVolumeRatio | attribute |
| froth test | FrothTest | verification case |
| maximum cycle time | maxCycleTime | attribute |
| maximum surface temperature | maxSurfaceTemp | attribute |
| lid | Lid | part definition |
| user | User | actor |
| make frothed milk | MakeFrothedMilk | use case |
| clean the frother | CleanFrother | use case |
| heat flow | heatFlow | attribute |
| heating interface | heating (in MilkFrother) | interface |
| drive torque | torque | attribute |
| milk | Milk | item |
| frothing procedure | Froth | activity |
| fill the jug | fillJug | action |
| select a mode | selectMode | action |
| heat and spin | heatAndSpin | action |
| serve | serve | action |
| frother mode | FrotherStates | state machine |
| off | off | operating mode |
| heating | heating (in FrotherStates) | operating mode |
| frothing | frothing | operating mode |
| cooldown | cooldown | operating mode |
| overheating | OverTemp | trigger event |
| heating energy balance | HeatingEnergy | constraint |
| foam ratio formula | FoamRatio | calculation |
| foam ratio | foamRatio | attribute |
| heat balance | heatBalance | constraint use |
| foam calculation | foam | calculation use |
| requirements | Requirements | package |
| structure | Structure | package |
| engineering analysis | Parametrics | package |
| behavior | Behavior | package |
| traceability | Traceability | package |
| heating power | power | attribute |
| heating time | time (in HeatingEnergy) | attribute |
| mass of milk heated | mass | attribute |
| temperature rise | deltaT | attribute |
| rotational speed | rpm (in FoamRatio) | attribute |
| frothing time | time (in FoamRatio) | attribute |
| supply voltage | voltage | attribute |
| milk volume | volume | attribute |
| milk temperature | temperature | attribute |
| target temperature | targetTemp | attribute |
| whisk speed | rpm (in MagneticWhisk) | attribute |
| frother cycle time | cycleTime (in MilkFrother) | attribute |
| frother surface temperature | surfaceTemp (in MilkFrother) | attribute |

### Table E. About this report

| Item | Detail |
|---|---|
| Model file | milk_frother.sysml (SysML v2 text), source a4758a452d98 |
| Built from | the parser, with no model call, for every count, list, figure and table |
| Analysis checks passed | 4 of 4 (requirements, structure, behavior and packages) |
| Parser warnings | 0 |
| Plain names | 58 set by the researcher, 0 proposed by the model, 0 split from the technical name |
