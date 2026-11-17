> Rendered by the code (`python run_sysml.py report examples/milk_frother.sysml --role all --mock`) on the mock backend, so the notes marked *written by the model* are mock text.

# Final Report: milk frother model for the mechanical engineer

milk_frother.sysml · source a4758a452d98 · report 2026-11-16 · Built from the model file; notes marked *written by the model* were fact-checked.

## 1. Executive summary and model organization

*Mock summary for the mechanical reader: this report comes from the model file.* (written by the model)

This report summarizes the model of the milk frother (MilkFrother) for the design of its parts. The model is written in SysML v2 text in the file milk_frother.sysml.

For mechanical design, the model gives four main parts, three links between them and two equations. It fills in 1 of 11 design values, and no attribute carries a unit, so no requirement limit can be checked against the design. The model is organized into five packages: requirements, structure, engineering analysis (Parametrics), behavior and traceability (Figure 1).

*Figure 1. How the model is organized into packages (package diagram).*

*Mock note: read the summary section.* (written by the model)

## 2. System structure and interfaces

The milk frother (MilkFrother) is made of four main parts: the power base (base), the jug, the whisk and the lid. The power base contains the controller. In all, the part tree holds six parts, counting the milk frother itself. Figure 2 shows the parts and the definition each one uses.

*Figure 2. The parts of the milk frother (block definition diagram).*

The model describes the power base as “Mains-connected base with the controller and induction coil.” For the controller, it says: “Microcontroller that runs the frothing modes and the thermal cut-off.” The jug is described as “Removable stainless steel jug that holds the milk.” The model describes the whisk as “Whisk driven through the jug wall by a magnetic coupling.” For the lid, it says: “Insulated lid that limits spills and heat loss.”

The model names 11 design attributes on its parts, ports and items, and fills in 1 of 11. The one value given is for the jug capacity (capacity): 0.3, with no unit stated. The other ten are named but empty; the appendix tables A and B list them. None of the 21 attributes in the model is typed with a unit.

Figure 3 shows how the parts connect. Parts connect through ports, and 4 of 5 are connected. The power base passes heat flow (heatFlow) to the jug through the heating interface (heating), which carries a heat port (HeatPort), from its heat outlet (coilOut) to the heat inlet (heatIn) of the jug. It also passes drive torque (torque) to the whisk, from its drive outlet (driveOut) to the drive inlet (driveIn) of the whisk. Milk flows from the jug to the whisk; the model gives it two attributes, milk volume (volume) and milk temperature (temperature). None of these carried quantities has a value in the model. The mains power inlet (mainsIn) on the power base, which takes in supply voltage (voltage), is not connected to anything in the model.

*Figure 3. Connections between the parts of the milk frother (internal block diagram).*

*Mock note: read the structure section.* (written by the model)

## 3. Requirements on each part

Two requirements apply to the milk frother (MilkFrother) as a whole: froth quality (frothQuality) and cycle time (cycleTime). One requirement applies to the lid: surface temperature (surfaceTemp). The ease of cleaning requirement (cleanability) is assigned to no part; its text names the jug and the whisk, but the model links neither part to it. No requirement is linked directly to the power base (base), the controller, the jug or the whisk. Figure 4 shows each requirement with the element linked to it and the check planned for it.

*Figure 4. Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram).*

The froth quality requirement sets the minimum volume ratio (minVolumeRatio) at 2.0. For the cycle time requirement, the limit is the maximum cycle time (maxCycleTime) at 120.0. The surface temperature requirement sets the maximum surface temperature (maxSurfaceTemp) at 45.0. No limit carries a unit in the model. Only the froth quality requirement has a verification case: the froth test (FrothTest), which the model describes as “Measure foam volume after one cycle with 200 ml whole milk.” The model states no verification method and holds no test results.

*Mock note: read the requirements section.* (written by the model)

## 4. Parametric analysis and trade studies

The model contains two equations. The heating energy balance (HeatingEnergy) is a constraint: `power * time == mass * 3900 * deltaT`. Its inputs are heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT). The foam ratio formula (FoamRatio) is a calculation: `ratio = 1 + 0.0004 * rpm * time / 60`. Its inputs are rotational speed (rpm) and frothing time (time), and its result is the calculated foam ratio (ratio). The model uses them as the heat balance (heatBalance) and the foam calculation (foam) in the frother analysis (frotherAnalysis).

Numbers inside the equations (3900, 1, 0.0004 and 60) are shown as written; the model does not say what they stand for.

Only one link ties an equation to the design: the calculated foam ratio of the foam ratio formula is bound to the foam ratio (foamRatio), which has no value. No input of either equation is bound to a design value, so the model gives the equations no input values.

Three requirements state a limit value. For the froth quality requirement (frothQuality), the model ties the limit to the foam ratio through `frother.foamRatio >= minVolumeRatio`, but that attribute has no value, so the check cannot be computed. For the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp), no expression ties the limit to a design value. The model therefore cannot show whether any limit is met.

The model holds no analysis cases, so it records no simulation results or trade studies. Figure 5 shows the equations and what they are tied to.

*Figure 5. Equations in the model and the design values they are tied to (parametric diagram).*

*Mock note: read the analysis section.* (written by the model)

## 5. System behavior

The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown'. It starts in 'off'. Start pressed (StartPressed) triggers the transition from 'off' to 'heating'. On temperature reached (TempReached), it moves from 'heating' to 'frothing'. Cycle done (CycleDone) moves it from 'frothing' to 'cooldown'. It goes from 'cooldown' back to 'off' without a trigger. Overheating (OverTemp) triggers the transition from 'heating' to 'off'.

The model does not assign these modes, or any steps, to a part. Figure 6 shows the modes and what switches between them.

*Figure 6. Operating modes of the milk frother and what switches between them (state machine diagram).*

*Mock note: read the behavior section.* (written by the model)

## 6. Operational context and stakeholder needs

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). The only port not connected inside the model is the mains power inlet (mainsIn) on the power base (base); the model does not show what it connects to outside the milk frother. Figure 7 shows the milk frother and its users.

*Figure 7. The milk frother, its users and their goals (context and use case diagram).*

*Mock note: read the context section.* (written by the model)

## 7. Open points and next steps

Points to raise with the systems engineer, in the order of the model's gap ranking:

- Link the ease of cleaning requirement (cleanability) to a design element, or record why none applies.
- Add a verification case for the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp).
- Connect the mains power inlet (mainsIn) on the power base (base), or state what it connects to outside the milk frother.
- Tie the inputs of the heat balance (heatBalance) to design values: heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT). Tie the inputs of the foam calculation (foam) to design values: rotational speed (rpm) and frothing time (time).
- Fill in the empty design values (10 of 11 have no value).
- Give the attributes units (0 of 21 have one).

For detailed design, the model states no coordinate systems, units, tolerances, dimensions, materials or margins. Mass properties, mechanical loads, thermal conditions and electrical power values appear only as names without values. It also holds no interface responsibilities, review analyses or verification results. Appendix table G lists these items.

Questions to put to the systems engineer: (written by the model)

- *Mock question: what closes the first gap?*
- *Mock question: what does the model leave open?*

## Reference appendix

### Table A. Parts and known values

| Part | Defined as | Contains | Values | Ports |
|---|---|---|---|---|
| milk frother (MilkFrother) | whole system | power base, jug, whisk, lid | foam ratio (foamRatio): no value; frother cycle time (cycleTime): no value; frother surface temperature (surfaceTemp): no value | none |
| power base (base) | power base (PowerBase) | controller | none | mains power inlet (mainsIn), heat outlet (coilOut), drive outlet (driveOut) |
| controller | controller | none | target temperature (targetTemp): no value | none |
| jug | jug | none | jug capacity (capacity): 0.3, no unit | heat inlet (heatIn) |
| whisk | magnetic whisk (MagneticWhisk) | none | whisk speed (rpm): no value | drive inlet (driveIn) |
| lid | lid | none | none | none |

### Table B. Connections and open ports

| From | To | Through | What passes |
|---|---|---|---|
| power base (base), heat outlet (coilOut) | jug, heat inlet (heatIn) | heating interface (heating) | heat flow (heatFlow): no value |
| power base (base), drive outlet (driveOut) | whisk, drive inlet (driveIn) | unnamed connection | drive torque (torque): no value |
| jug | whisk | flow | milk: milk volume (volume), milk temperature (temperature), no values |
| power base (base), mains power inlet (mainsIn) | not connected |  | supply voltage (voltage): no value |

### Table C. Requirements at a glance

| Requirement | What it asks | Limit | Linked design element | Verification case |
|---|---|---|---|---|
| froth quality (frothQuality) | Milk shall be frothed to at least double its volume. | minimum volume ratio (minVolumeRatio) = 2.0 | milk frother (MilkFrother), whole system | froth test (FrothTest) |
| cycle time (cycleTime) | A full frothing cycle shall complete within 120 s. | maximum cycle time (maxCycleTime) = 120.0 | milk frother (MilkFrother), whole system | none |
| surface temperature (surfaceTemp) | Outer surface temperature shall stay below 45 C for safe handling. | maximum surface temperature (maxSurfaceTemp) = 45.0 | lid | none |
| ease of cleaning (cleanability) | The jug and whisk shall be removable for washing. | none | none | none |

### Table D. Equations and limit checks

| Equation | Kind | Expression | Tied to a design value |
|---|---|---|---|
| heating energy balance (HeatingEnergy) | constraint | `power * time == mass * 3900 * deltaT` | not tied: heating power, heating time, mass of milk heated, temperature rise |
| foam ratio formula (FoamRatio) | calculation | `ratio = 1 + 0.0004 * rpm * time / 60` | calculated foam ratio (ratio) to foam ratio (foamRatio); not tied: rotational speed, frothing time |

| Requirement | Limit | Compared with | Result |
|---|---|---|---|
| froth quality (frothQuality) | minimum volume ratio (minVolumeRatio) = 2.0 | foam ratio (foamRatio): no value | cannot be computed |
| cycle time (cycleTime) | maximum cycle time (maxCycleTime) = 120.0 | no design value named | cannot be computed |
| surface temperature (surfaceTemp) | maximum surface temperature (maxSurfaceTemp) = 45.0 | no design value named | cannot be computed |

### Table E. Operating modes

| From | Trigger | To |
|---|---|---|
| start | none | off |
| off | start pressed (StartPressed) | heating |
| heating | temperature reached (TempReached) | frothing |
| frothing | cycle done (CycleDone) | cooldown |
| cooldown | none | off |
| heating | overheating (OverTemp) | off |

### Table F. Open points in the model

| # | What is open | Why it matters |
|---|---|---|
| 1 | The ease of cleaning requirement (cleanability) has no design element. | A requirement with no design element has nothing accountable for it. |
| 2 | The cycle time requirement (cycleTime) has no verification case. | A requirement with no verification case has no planned evidence. |
| 3 | The surface temperature requirement (surfaceTemp) has no verification case. | A requirement with no verification case has no planned evidence. |
| 4 | The mains power inlet (mainsIn) on the power base (base) is never connected. | An open port blocks integration. |
| 5 | The inputs heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT) of the heat balance (heatBalance) are not tied to design values. | Unbound analysis inputs block sizing. |
| 6 | The inputs rotational speed (rpm) and frothing time (time) of the foam calculation (foam) are not tied to design values. | Unbound analysis inputs block sizing. |
| 7 | 10 of 11 design values are empty. | Missing values are the most numerous and least specific gaps. |
| 8 | 21 of 21 attributes are not typed by a quantity type, so no unit is stated. | Without quantity types the units of a value are not stated. |

### Table G. Physical data the model does not hold

| Item | In the model? |
|---|---|
| Mass properties | partly: only as an equation input (mass of milk heated) |
| Coordinate systems | not found |
| Units | not found: 0 of 21 attributes have a unit |
| Tolerances | not found |
| Dimensions | not found |
| Materials | not found |
| Mechanical loads | partly: drive torque is named, with no value |
| Thermal conditions | partly: heat flow, milk temperature, target temperature and frother surface temperature are named, with no values |
| Electrical power values | partly: supply voltage is named, with no value; heating power is an equation input |
| Interface responsibilities | not in the model |
| Review analyses | not in the model; the model has two equations |
| Margins | not found |
| Verification results | not in the model |

### Table H. Terms and plain names used in this report

| Term | Meaning |
|---|---|
| package | a package is a folder that groups model elements |
| part | a part is one component inside the system |
| attribute | an attribute is a named property, with or without a value |
| port | a port is a named point on a part's boundary where something crosses |
| requirement | a requirement is a statement the system shall meet |
| verification case | a verification case is a planned check that a requirement is met |
| constraint | a constraint is an equation that values must obey |
| calculation | a calculation computes a result from inputs |
| bound | a bound value is made equal to another value in the model |
| operating mode | an operating mode is a state the system can be in |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |

| Plain name | Technical name | Kind | Source of the plain name |
|---|---|---|---|
| milk frother | MilkFrother | system (part definition) | researcher |
| requirements | Requirements | package | researcher |
| structure | Structure | package | researcher |
| engineering analysis | Parametrics | package | researcher |
| behavior | Behavior | package | researcher |
| traceability | Traceability | package | researcher |
| power base | base | part | researcher |
| jug | jug | part | researcher |
| whisk | whisk | part | researcher |
| lid | lid | part | researcher |
| controller | controller | part | researcher |
| jug capacity | capacity | attribute | researcher |
| heat flow | heatFlow | attribute | researcher |
| heating interface | heating (in MilkFrother) | interface | researcher |
| heat port | HeatPort | port definition | researcher |
| heat outlet | coilOut | port | researcher |
| heat inlet | heatIn | port | researcher |
| drive torque | torque | attribute | researcher |
| drive outlet | driveOut | port | researcher |
| drive inlet | driveIn | port | researcher |
| milk | Milk | item | researcher |
| milk volume | volume | attribute | researcher |
| milk temperature | temperature | attribute | researcher |
| mains power inlet | mainsIn | port | researcher |
| supply voltage | voltage | attribute | researcher |
| froth quality | frothQuality | requirement | researcher |
| cycle time | cycleTime (in Requirements) | requirement | researcher |
| lid | Lid | part definition | researcher |
| surface temperature | surfaceTemp (in Requirements) | requirement | researcher |
| ease of cleaning | cleanability | requirement | researcher |
| minimum volume ratio | minVolumeRatio | attribute | researcher |
| maximum cycle time | maxCycleTime | attribute | researcher |
| maximum surface temperature | maxSurfaceTemp | attribute | researcher |
| froth test | FrothTest | verification case | researcher |
| heating energy balance | HeatingEnergy | constraint | researcher |
| heating power | power | attribute | researcher |
| heating time | time (in HeatingEnergy) | attribute | researcher |
| mass of milk heated | mass | attribute | researcher |
| temperature rise | deltaT | attribute | researcher |
| foam ratio formula | FoamRatio | calculation | researcher |
| rotational speed | rpm (in FoamRatio) | attribute | researcher |
| frothing time | time (in FoamRatio) | attribute | researcher |
| calculated foam ratio | ratio | attribute | researcher |
| heat balance | heatBalance | constraint use | researcher |
| foam calculation | foam | calculation use | researcher |
| frother analysis | frotherAnalysis | part | researcher |
| foam ratio | foamRatio | attribute | researcher |
| frother mode | FrotherStates | state machine | researcher |
| off | off | operating mode | researcher |
| heating | heating (in FrotherStates) | operating mode | researcher |
| frothing | frothing | operating mode | researcher |
| cooldown | cooldown | operating mode | researcher |
| start pressed | StartPressed | trigger event | researcher |
| temperature reached | TempReached | trigger event | researcher |
| cycle done | CycleDone | trigger event | researcher |
| overheating | OverTemp | trigger event | researcher |
| user | User | actor | researcher |
| make frothed milk | MakeFrothedMilk | use case | researcher |
| clean the frother | CleanFrother | use case | researcher |
| frother cycle time | cycleTime (in MilkFrother) | attribute | researcher |
| frother surface temperature | surfaceTemp (in MilkFrother) | attribute | researcher |
| power base | PowerBase | part definition | researcher |
| controller | Controller | part definition | researcher |
| target temperature | targetTemp | attribute | researcher |
| jug | Jug | part definition | researcher |
| magnetic whisk | MagneticWhisk | part definition | researcher |
| whisk speed | rpm (in MagneticWhisk) | attribute | researcher |

### Table I. About this report

| Item | Detail |
|---|---|
| Model file | milk_frother.sysml (SysML v2 text), source a4758a452d98 |
| Built from | the parser, with no model call, for every count, list, figure and table |
| Analysis checks passed | 4 of 4 (requirements, structure, behavior and packages) |
| Parser warnings | 0 |
| Plain names | 67 set by the researcher, 0 proposed by the model, 0 split from the technical name |
| Text written by the model | ten notes, marked "written by the model"; fact check: 8 of 8 claims supported |
