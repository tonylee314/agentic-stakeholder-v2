# Milk Frother System Model

*Summary of the SysML v2 model*

Prepared for the Systems Engineer

SysML Lens · milk_frother.sysml · Nov 19, 2026

Built from the model file.

## 1. Executive summary

The model describes itself as “System model of a countertop electric milk frother, the design challenge used in the frother_gabm fixation study.” The system of interest is the milk frother (MilkFrother), which is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. It holds four requirements: 3 of 4 are linked to a design element by a satisfy link, and 1 of 4 has a verification case. In all, 4 of 5 ports are connected. It fills in 1 of 11 design values and no attribute carries a unit, so no requirement limit can be checked against the design. The parser read the model with no warnings.

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). Both use cases name the milk frother as their subject. Neither use case is linked to an action or an operating mode.

The froth quality requirement (frothQuality) is linked by a satisfy link to the milk frother as a whole and has the verification case froth test (FrothTest). The cycle time requirement (cycleTime) is linked by a satisfy link to the milk frother as a whole but has no verification case. The surface temperature requirement (surfaceTemp) is linked by a satisfy link to the lid but has no verification case. The ease of cleaning requirement (cleanability) is linked to no design element and has no verification case. The model records which verification case checks a requirement, not the result of that check.

The power base contains the controller. The heating interface (heating) joins the heat outlet (coilOut) of the power base to the heat inlet (heatIn) of the jug, using the heat port (HeatPort), which carries heat flow (heatFlow). An unnamed connection joins the drive outlet (driveOut) of the power base to the drive inlet (driveIn) of the whisk, using the torque port (TorquePort), which carries drive torque (torque). The heat inlet and the drive inlet are conjugated. Milk flows directly from the jug to the whisk, and the model gives it two attributes, milk volume (volume) and milk temperature (temperature). The mains power inlet (mainsIn) on the power base, which takes in supply voltage (voltage), is not connected to anything in the model. 5 of 5 ports are typed by a port definition.

The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown'. It starts in 'off'. Its five transitions run: from 'off' to 'heating' on start pressed (StartPressed); from 'heating' to 'frothing' on temperature reached (TempReached); from 'frothing' to 'cooldown' on cycle done (CycleDone); from 'cooldown' to 'off' with no trigger; and from 'heating' to 'off' on overheating (OverTemp). The frothing procedure (Froth) lists four actions in order: fill the jug (fillJug), select a mode (selectMode), heat and spin (heatAndSpin) and serve. The model assigns none of these steps or modes to a part.

The model contains two equations. The heating energy balance (HeatingEnergy) takes heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT) as inputs. None of its inputs is tied to a design value. The foam ratio formula (FoamRatio) takes rotational speed (rpm) and frothing time (time) as inputs and gives the calculated foam ratio (ratio). None of its inputs is tied to a design value. Its calculated foam ratio is tied to the foam ratio (foamRatio), which has no value in the model. The model holds no analysis cases, so it records no simulation results or trade studies.

Section 2 says who uses the system and for what, and names the port that is not connected inside the model. Section 3 gives the statement, definition, limits and links of each requirement and the verification cases that check them. Section 4 lists the parts, the connections with their port definitions, the flows and the design values. Section 5 gives the steps in order, every mode transition and whether the modes can be reached from the start. Section 6 covers the equations, how they tie to design values and whether any requirement limit can be checked. Section 7 gives the results of 11 model-quality checks (three pass, six fail), the model edits to make next and the data the model cannot hold. Section 8 shows the five packages, what each holds and the libraries the root package imports. The reference appendix holds the tables behind these sections, including the traceability matrix and the model-quality checklist.

The largest gaps are: no design element is linked to the ease of cleaning requirement; no verification case checks the cycle time requirement and the surface temperature requirement; and the mains power inlet on the power base is not connected to anything inside the model. These are gaps in the model, not a risk assessment.

## 2. Operational context and stakeholder needs

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). The model describes the use case 'make frothed milk' as “The user prepares hot frothed milk for a drink.” The use case 'clean the frother' has no description. Both use cases name the milk frother (MilkFrother) as their subject. Neither use case is linked to an action or an operating mode. The only port not connected inside the model is the mains power inlet (mainsIn) on the power base (base); the model does not show what it connects to outside the milk frother. The model does not name stakeholders or concerns, and it does not mark any requirement as a stakeholder need. Figure 1 shows the milk frother, its actor and the use cases.

*Figure 1: The milk frother, its users and their goals (context and use case diagram).*

## 3. Requirements and traceability

The model holds four requirements. 3 of 4 are linked to a design element by a satisfy link, and 1 of 4 has a verification case. All four requirements name the milk frother (MilkFrother) as their subject. No requirement has a parent or child requirement; the parser reads containment only. Figure 2 shows each requirement, its satisfy links and its verification case.

*Figure 2: Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram).*

The froth quality requirement (frothQuality) states: “Milk shall be frothed to at least double its volume.” Its definition, FrothQualityReq, sets the minimum volume ratio (minVolumeRatio) at 2.0 with no unit. It is linked by a satisfy link to the milk frother as a whole and verified by the froth test (FrothTest).

The cycle time requirement (cycleTime) requires: “A full frothing cycle shall complete within 120 s.” Its definition, CycleTimeReq, sets the maximum cycle time (maxCycleTime) at 120.0 with no unit. It is also assigned to the milk frother as a whole, but no verification case checks it.

According to the surface temperature requirement (surfaceTemp), “Outer surface temperature shall stay below 45 C for safe handling.” Its definition, SurfaceTempReq, sets the maximum surface temperature (maxSurfaceTemp) at 45.0 with no unit. The model assigns it to the lid, but no verification case checks it.

Finally, the ease of cleaning requirement (cleanability) states: “The jug and whisk shall be removable for washing.” Its definition, CleanabilityReq, sets no limit value. No design element is linked to it, and no verification case checks it. Its text names the jug and the whisk, but the model links neither part to it.

The froth test is described as “Measure foam volume after one cycle with 200 ml whole milk.” It states no verification method.

The model records which verification case checks a requirement, not the result of that check.

## 4. System structure and interfaces

The milk frother (MilkFrother) is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. The power base contains the controller. The part tree holds six parts in all, counting the milk frother itself. Across parts, ports and items the model names 11 design attributes and fills in 1 of 11: the jug capacity (capacity) is 0.3, with no unit stated. None of the 21 attributes in the model, including requirement limits and equation parameters, is typed with a unit. Figure 3 shows the parts and their definitions.

*Figure 3: The parts of the milk frother (block definition diagram).*

5 of 5 ports are typed by a port definition, and 4 of 5 are connected. Two connections join the parts. The heating interface (heating) joins the heat outlet (coilOut) of the power base to the heat inlet (heatIn) of the jug, using the heat port (HeatPort) definition, which carries heat flow (heatFlow). An unnamed connection joins the drive outlet (driveOut) of the power base to the drive inlet (driveIn) of the whisk, using the torque port (TorquePort) definition, which carries drive torque (torque). The heat inlet and the drive inlet are conjugated. A flow of milk goes from the jug to the whisk directly, not through ports; the item has milk volume (volume) and milk temperature (temperature). The mains power inlet (mainsIn) on the power base, typed by the power port (PowerPort), is never connected. No carried quantity has a value. Figure 4 shows the parts, their ports and the links between them.

*Figure 4: Connections between the parts of the milk frother (internal block diagram).*

## 5. System behavior

The frothing procedure (Froth) is an activity of four actions in sequence: fill the jug (fillJug), select a mode (selectMode), heat and spin (heatAndSpin) and serve. Figure 5 shows the steps in order.

*Figure 5: Steps of the frothing procedure in order (activity diagram).*

The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown', linked by six transitions, counting the entry into 'off'. Start pressed (StartPressed) triggers the transition from 'off' to 'heating'. On temperature reached (TempReached), it moves from 'heating' to 'frothing'. Cycle done (CycleDone) moves it from 'frothing' to 'cooldown'. It goes from 'cooldown' back to 'off' without a trigger. Overheating (OverTemp) triggers the transition from 'heating' to 'off'. All four modes are reachable from the start, and no mode is a dead end.

Figure 6 shows the modes and the transitions between them.

*Figure 6: Operating modes of the milk frother and what switches between them (state machine diagram).*

The model has no perform, exhibit or allocate link, so no part is assigned to carry out any step or mode.

The model defines no messages between parts, so no sequence diagram is drawn.

## 6. Parametric analysis and trade studies

The model contains two equations. The heating energy balance (HeatingEnergy) is a constraint: `power * time == mass * 3900 * deltaT`. Its inputs are heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT). The foam ratio formula (FoamRatio) is a calculation: `ratio = 1 + 0.0004 * rpm * time / 60`. Its inputs are rotational speed (rpm) and frothing time (time), and its result is the calculated foam ratio (ratio). The model uses them as the heat balance (heatBalance) and the foam calculation (foam) in the frother analysis (frotherAnalysis).

One bind ties an equation to the design: the calculated foam ratio of the foam ratio formula is bound to the foam ratio (foamRatio), which has no value. None of the six equation inputs is bound. Numbers inside the equations (3900, 1, 0.0004 and 60) are shown as written. Three requirements state a limit value. For the froth quality requirement (frothQuality), the constraint `frother.foamRatio >= minVolumeRatio` ties the limit to the foam ratio, but that attribute has no value, so the check cannot be computed. The limits maximum cycle time (maxCycleTime) and maximum surface temperature (maxSurfaceTemp) appear in no constraint. No limit check can be computed from the model.

The model holds no analysis cases, so it records no simulation results or trade studies. Figure 7 shows the equations, their uses and the bind to the design.

*Figure 7: Equations in the model and the design values they are tied to (parametric diagram).*

## 7. Open points and next steps

Of 11 model-quality checks, three pass, six fail and two are for information only. The failing checks are requirement hierarchy, requirements linked to design, requirements verified, parts that carry behavior, ports connected and units on interface quantities. The passing checks are ports and flows typed, modes reachable and parser read everything. Appendix table F gives the count behind each check.

Model edits to make next, in the order of the gap ranking:

- Link the ease of cleaning requirement (cleanability) to a design element, or record why none applies.
- Add a verification case for the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp).
- Connect the mains power inlet (mainsIn) on the power base (base), or state what it connects to outside the milk frother.
- Tie the inputs of the heat balance (heatBalance) to design values: heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT). Tie the inputs of the foam calculation (foam) to design values: rotational speed (rpm) and frothing time (time).
- Assign the frothing procedure (Froth) and the frother mode (FrotherStates) to the parts that carry them out.
- Fill in the empty design values (10 of 11 have no value).
- Give the attributes units (0 of 21 have one).

These are gaps in the model, not a risk assessment.

The model states no units, verification methods or requirement owners. It cannot hold interface responsibilities, verification results, interface approval status or allocation history without data from outside the model or a second model version.

## 8. Model organization

Its root package, the milk frother model (MilkFrotherModel), holds five packages. The requirements package holds four requirement definitions and four requirements; the model describes it as “Stakeholder and system requirements for the frother.” Next, the structure package has three port definitions, one item definition and six part definitions; its description reads “Physical architecture: definitions (BDD) and the assembled frother (IBD).” The engineering analysis package (Parametrics) contains one constraint definition, one calculation definition and one part, described as “Engineering analysis linking power, time and temperature.” The behavior package holds one part definition, two use case definitions, one action definition, one state definition and four attribute definitions; the model describes it as “How the frother is used and how it operates.” Next, the traceability package has one verification definition. The root package imports two libraries, ScalarValues and ISQ. 17 of 60 key elements carry a description. Figure 8 shows the packages and the number of elements in each.

*Figure 8: How the model is organized into packages (package diagram).*

## Reference appendix

### Table A. Traceability matrix

| Requirement | What it asks | Definition and limits | Linked design element | Verification case | Method | Open |
|---|---|---|---|---|---|---|
| froth quality (frothQuality) | Milk shall be frothed to at least double its volume. | FrothQualityReq; minimum volume ratio (minVolumeRatio) = 2.0 | milk frother (MilkFrother) | froth test (FrothTest) | not stated | nothing |
| cycle time (cycleTime) | A full frothing cycle shall complete within 120 s. | CycleTimeReq; maximum cycle time (maxCycleTime) = 120.0 | milk frother (MilkFrother) | none | not stated | no verification case |
| surface temperature (surfaceTemp) | Outer surface temperature shall stay below 45 C for safe handling. | SurfaceTempReq; maximum surface temperature (maxSurfaceTemp) = 45.0 | lid | none | not stated | no verification case |
| ease of cleaning (cleanability) | The jug and whisk shall be removable for washing. | CleanabilityReq | none | none | not stated | no design element and no verification case |

### Table B. Ports and links

| Port or link | Port definition | Carries | Connected to |
|---|---|---|---|
| power base (base), mains power inlet (mainsIn) | power port (PowerPort) | supply voltage (voltage), in | not connected |
| power base (base), heat outlet (coilOut) | heat port (HeatPort) | heat flow (heatFlow), out | jug, heat inlet (heatIn) |
| power base (base), drive outlet (driveOut) | torque port (TorquePort) | drive torque (torque), out | whisk, drive inlet (driveIn) |
| jug, heat inlet (heatIn) | heat port (HeatPort), conjugated | heat flow (heatFlow), in | power base (base), heat outlet (coilOut) |
| whisk, drive inlet (driveIn) | torque port (TorquePort), conjugated | drive torque (torque), in | power base (base), drive outlet (driveOut) |
| flow from jug to whisk | none (part to part) | milk: milk volume (volume), milk temperature (temperature) | not through ports |

### Table C. Parts and known values

| Part | Defined as | Contains | Values |
|---|---|---|---|
| milk frother (MilkFrother) | whole system | power base, jug, whisk, lid | foam ratio (foamRatio): no value; frother cycle time (cycleTime): no value; frother surface temperature (surfaceTemp): no value |
| power base (base) | power base (PowerBase) | controller | none |
| controller | controller | none | target temperature (targetTemp): no value |
| jug | jug | none | jug capacity (capacity): 0.3, no unit |
| whisk | magnetic whisk (MagneticWhisk) | none | whisk speed (rpm): no value |
| lid | lid | none | none |

### Table D. Equations and limit checks

| Equation | Kind | Expression | Bound | Not bound |
|---|---|---|---|---|
| heating energy balance (HeatingEnergy) | constraint | `power * time == mass * 3900 * deltaT` | none | heating power, heating time, mass of milk heated, temperature rise |
| foam ratio formula (FoamRatio) | calculation | `ratio = 1 + 0.0004 * rpm * time / 60` | calculated foam ratio (ratio) to foam ratio (foamRatio) | rotational speed, frothing time |

| Requirement | Limit | Compared with | Result |
|---|---|---|---|
| froth quality (frothQuality) | minimum volume ratio (minVolumeRatio) = 2.0 | foam ratio (foamRatio): no value | cannot be computed |
| cycle time (cycleTime) | maximum cycle time (maxCycleTime) = 120.0 | appears in no constraint | cannot be computed |
| surface temperature (surfaceTemp) | maximum surface temperature (maxSurfaceTemp) = 45.0 | appears in no constraint | cannot be computed |

### Table E. Operating modes and transitions

| From | Trigger | To |
|---|---|---|
| start | none | off |
| off | start pressed (StartPressed) | heating |
| heating | temperature reached (TempReached) | frothing |
| frothing | cycle done (CycleDone) | cooldown |
| cooldown | none | off |
| heating | overheating (OverTemp) | off |

### Table F. Model-quality checklist

| Check | Count in the model | Result |
|---|---|---|
| Does each requirement have a parent or child requirement? | 0 of 4 (containment only is parsed) | fail |
| Is each requirement allocated to structure (satisfied)? | 3 of 4 | fail |
| Is each requirement verified? | 1 of 4 | fail |
| Does each part perform a function (action or state)? | 0 of 6 | fail |
| Are all ports connected? | 4 of 5 | fail |
| Are all ports and flows typed? | 5 of 5 ports, 1 of 1 flow | pass |
| Do interface quantities have units? | 0 of 3 port attributes | fail |
| Design attributes without a value (TBD proxy) | 10 of 11 | info |
| Are all states reachable, with no dead ends? | 4 of 4 reachable, 0 terminal | pass |
| Are key elements documented? | 17 of 60 | info |
| Did the parser read every construct? | 0 warnings | pass |

### Table G. Open points in the model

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
| 9 | 21 of 21 attributes are not typed by a quantity type, so no unit is stated. | Without quantity types the units of a value are not stated. |

### Table H. What the model does not hold

| Item | In the model? |
|---|---|
| Units | not found: 0 of 21 attributes have a unit |
| Interface responsibilities | not in the model |
| Verification methods | not found: 0 of 1 verification cases state a method |
| Verification results | not in the model, nor success criteria, facility, phase or performing organization |
| Requirement owners | not found: no owner or rationale attribute |
| Interface approval status | not in the model; 10 of 11 design values are empty |
| Allocation history | needs a second version of the model |

### Table I. Terms and plain names used in this report

| Term | Meaning |
|---|---|
| part | a part is one component inside the system |
| requirement | a requirement is a statement the system shall meet |
| satisfy link | a satisfy link names the design element meant to meet a requirement |
| verification case | a verification case is a planned check that a requirement is met |
| port | a port is a named point on a part's boundary where something crosses |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
| conjugated | a conjugated port mirrors its definition, so what flows out of the definition flows in here |
| operating mode | an operating mode is a state the system can be in |
| action | an action is one step of behavior |
| attribute | an attribute is a named property, with or without a value |
| connection | a connection links a port on one part to a port on another |
| flow | a flow is something that moves from one part to another |
| transition | a transition is a change from one mode to another, set off by a trigger event |
| sequence diagram | a sequence diagram shows the messages parts exchange over time |
| constraint | a constraint is an equation that values must obey |
| calculation | a calculation computes a result from inputs |
| bound | a bound value is made equal to another value in the model |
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
| user | User | actor |
| make frothed milk | MakeFrothedMilk | use case |
| clean the frother | CleanFrother | use case |
| froth quality | frothQuality | requirement |
| froth test | FrothTest | verification case |
| cycle time | cycleTime (in Requirements) | requirement |
| surface temperature | surfaceTemp (in Requirements) | requirement |
| lid | Lid | part definition |
| ease of cleaning | cleanability | requirement |
| controller | controller | part |
| heating interface | heating (in MilkFrother) | interface |
| heat outlet | coilOut | port |
| heat inlet | heatIn | port |
| heat port | HeatPort | port definition |
| heat flow | heatFlow | attribute |
| drive outlet | driveOut | port |
| drive inlet | driveIn | port |
| torque port | TorquePort | port definition |
| drive torque | torque | attribute |
| milk | Milk | item |
| milk volume | volume | attribute |
| milk temperature | temperature | attribute |
| mains power inlet | mainsIn | port |
| supply voltage | voltage | attribute |
| frother mode | FrotherStates | state machine |
| off | off | operating mode |
| heating | heating (in FrotherStates) | operating mode |
| frothing | frothing | operating mode |
| cooldown | cooldown | operating mode |
| start pressed | StartPressed | trigger event |
| temperature reached | TempReached | trigger event |
| cycle done | CycleDone | trigger event |
| overheating | OverTemp | trigger event |
| frothing procedure | Froth | activity |
| fill the jug | fillJug | action |
| select a mode | selectMode | action |
| heat and spin | heatAndSpin | action |
| serve | serve | action |
| heating energy balance | HeatingEnergy | constraint |
| heating power | power | attribute |
| heating time | time (in HeatingEnergy) | attribute |
| mass of milk heated | mass | attribute |
| temperature rise | deltaT | attribute |
| foam ratio formula | FoamRatio | calculation |
| rotational speed | rpm (in FoamRatio) | attribute |
| frothing time | time (in FoamRatio) | attribute |
| calculated foam ratio | ratio | attribute |
| foam ratio | foamRatio | attribute |
| minimum volume ratio | minVolumeRatio | attribute |
| maximum cycle time | maxCycleTime | attribute |
| maximum surface temperature | maxSurfaceTemp | attribute |
| jug capacity | capacity | attribute |
| power port | PowerPort | port definition |
| heat balance | heatBalance | constraint use |
| foam calculation | foam | calculation use |
| frother analysis | frotherAnalysis | part |
| milk frother model | MilkFrotherModel | package |
| requirements | Requirements | package |
| structure | Structure | package |
| engineering analysis | Parametrics | package |
| behavior | Behavior | package |
| traceability | Traceability | package |
| frother cycle time | cycleTime (in MilkFrother) | attribute |
| frother surface temperature | surfaceTemp (in MilkFrother) | attribute |
| controller | Controller | part definition |
| target temperature | targetTemp | attribute |
| jug | Jug | part definition |
| whisk speed | rpm (in MagneticWhisk) | attribute |

### Table J. About this report

| Item | Detail |
|---|---|
| Model file | milk_frother.sysml (SysML v2 text), source a4758a452d98 |
| Built from | the parser, with no model call, for every count, list, figure and table |
| Analysis checks passed | 4 of 4 (requirements, structure, behavior and packages) |
| Parser warnings | 0 |
| Plain names | 75 set by the researcher, 0 proposed by the model, 0 split from the technical name |
