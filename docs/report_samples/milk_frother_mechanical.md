# Milk Frother System Model

*Summary of the SysML v2 model*

Prepared for the Mechanical Engineer

SysML Lens · milk_frother.sysml · Nov 27, 2026

Built from the model file.

## 1. Executive summary

The model describes the milk frother (MilkFrother), which is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. It fills in 1 of 11 design values and no attribute carries a unit, so no requirement limit can be checked against the design. In all, 4 of 5 ports are connected. The model contains two equations, but none can be evaluated yet: no equation has all its inputs tied to design values. Section 4 sets them out.

The largest gaps are: no design element is linked to the ease of cleaning requirement (cleanability); no verification case checks the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp); and the mains power inlet (mainsIn) on the power base is not connected to anything inside the model. These are gaps in the model, not a risk assessment. Before the design can be checked, the model needs values for the ten empty design values, units on the attributes and design values tied to the equation inputs; section 7 lists the edits.

### Terms used in this report

| Term | Meaning |
|---|---|
| part | a part is one component inside the system |
| port | a port is a named point on a part's boundary where something crosses |
| attribute | an attribute is a named property, with or without a value |
| requirement | a requirement is a statement the system shall meet |
| verification case | a verification case is a planned check that a requirement is met |
| constraint | a constraint is an equation that values must obey |
| calculation | a calculation computes a result from inputs |
| bound | a bound value is made equal to another value in the model |
| operating mode | an operating mode is a state the system can be in |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
| package | a package is a folder that groups model elements |

## 2. System structure and interfaces

> **Key points**
>
> - Four main parts, six parts in all.
> - 4 of 5 ports connected; one open.
> - 1 of 11 design values filled in; no attribute has a unit.

The milk frother (MilkFrother) is made of four main parts: the power base (base, defined as PowerBase), the jug, the whisk (defined as MagneticWhisk) and the lid. The power base contains the controller. In all, the part tree holds six parts, counting the milk frother itself. Figure 1 shows the parts and the definition each one uses.

*Figure 1: The parts of the milk frother (block definition diagram).*

The model describes the power base as “Mains-connected base with the controller and induction coil.” For the controller, it says: “Microcontroller that runs the frothing modes and the thermal cut-off.” The jug is described as “Removable stainless steel jug that holds the milk.” The model describes the whisk as “Whisk driven through the jug wall by a magnetic coupling.” For the lid, it says: “Insulated lid that limits spills and heat loss.”

The model names 11 design attributes on its parts, ports and items, and fills in 1 of 11. The one value given is for the jug capacity (capacity): 0.3, with no unit stated. The other ten are named but empty; the appendix tables A and B list them. None of the 21 attributes in the model is typed with a unit.

Figure 2 shows how the parts connect. Parts connect through ports, and 4 of 5 are connected. The power base passes heat flow (heatFlow) to the jug through the heating interface (heating), which carries a heat port (HeatPort), from its heat outlet (coilOut) to the heat inlet (heatIn) of the jug. It also passes drive torque (torque) to the whisk, from its drive outlet (driveOut) to the drive inlet (driveIn) of the whisk. Milk flows from the jug to the whisk; the model gives it two attributes, milk volume (volume) and milk temperature (temperature). None of these carried quantities has a value in the model. The mains power inlet (mainsIn) on the power base, which takes in supply voltage (voltage), is not connected to anything in the model.

*Figure 2: Connections between the parts of the milk frother (internal block diagram).*

## 3. Requirements on each part

> **Key points**
>
> - Four requirements; 3 of 4 linked to a design element.
> - 1 of 4 has a verification case.
> - 3 of 4 state a limit; none can be checked against the design.

Two requirements apply to the milk frother (MilkFrother) as a whole: froth quality (frothQuality) and cycle time (cycleTime). One requirement applies to the lid: surface temperature (surfaceTemp). The ease of cleaning requirement (cleanability) is assigned to no part; its text names the jug and the whisk, but the model links neither part to it. No requirement is linked directly to the power base (base), the controller, the jug or the whisk. Figure 3 shows each requirement with the element linked to it and the check planned for it.

*Figure 3: Requirements, the design elements that meet them and the checks planned for them; a dashed outline marks a requirement no design element meets (requirement diagram).*

The froth quality requirement sets the minimum volume ratio (minVolumeRatio) at 2.0. For the cycle time requirement, the limit is the maximum cycle time (maxCycleTime) at 120.0. The surface temperature requirement sets the maximum surface temperature (maxSurfaceTemp) at 45.0. No limit carries a unit in the model. Only the froth quality requirement has a verification case: the froth test (FrothTest), which the model describes as “Measure foam volume after one cycle with 200 ml whole milk.” The model states no verification method and holds no test results.

## 4. Parametric analysis and trade studies

> **Key points**
>
> - Two equations; none can be evaluated from design values.
> - None of the six equation inputs is tied to a design value.
> - No requirement limit can be checked against a design value.
> - No analysis cases, simulation results or trade studies.

The model contains two equations, numbered below.

The heating energy balance (HeatingEnergy) is a constraint, Eq. (1):

$$
\mathit{power} \cdot \mathit{time} = \mathit{mass} \cdot 3900 \cdot \mathit{deltaT} \tag{1}
$$

where

- $\mathit{power}$: heating power, W
- $\mathit{time}$: heating time, s
- $\mathit{mass}$: mass of milk heated, kg
- $\mathit{deltaT}$: temperature rise, K
- $3900$: specific heat capacity of milk, in J/(kg·K)

The foam ratio formula (FoamRatio) is a calculation that gives the calculated foam ratio (ratio), Eq. (2):

$$
\mathit{ratio} = 1 + \frac{0.0004 \cdot \mathit{rpm} \cdot \mathit{time}}{60} \tag{2}
$$

where

- $\mathit{rpm}$: rotational speed, rev/min
- $\mathit{time}$: frothing time, s
- $\mathit{ratio}$: calculated foam ratio (result), dimensionless (foam volume over milk volume)
- $1$: the volume ratio before frothing (milk only, no foam)
- $0.0004$: foam gained per whisk revolution, an empirical coefficient
- $60$: seconds per minute, so rpm times time in seconds over 60 gives revolutions

The model uses them as the heat balance (heatBalance) and the foam calculation (foam) in the frother analysis (frotherAnalysis).

Only one link ties an equation to the design: the calculated foam ratio of the foam ratio formula is bound to the foam ratio (foamRatio), which has no value. No input of either equation is bound to a design value, so the model gives the equations no input values.

Three requirements state a limit value. For the froth quality requirement (frothQuality), the model ties the limit to the foam ratio through `frother.foamRatio >= minVolumeRatio`, but that attribute has no value, so the check cannot be computed. For the cycle time requirement (cycleTime) and the surface temperature requirement (surfaceTemp), no expression ties the limit to a design value. The model therefore cannot show whether any limit is met.

The model holds no analysis cases, so it records no simulation results or trade studies. Figure 4 shows the equations and what they are tied to.

*Figure 4: Equations in the model and the design values they are tied to (parametric diagram).*

## 5. System behavior

> **Key points**
>
> - Four operating modes and five transitions; all reachable from the start.
> - Four steps in the main activity.
> - No step or mode is assigned to a part.

The frother mode (FrotherStates) defines four operating modes: 'off', 'heating', 'frothing' and 'cooldown'. It starts in 'off'. Start pressed (StartPressed) triggers the transition from 'off' to 'heating'. On temperature reached (TempReached), it moves from 'heating' to 'frothing'. Cycle done (CycleDone) moves it from 'frothing' to 'cooldown'. It goes from 'cooldown' back to 'off' without a trigger. Overheating (OverTemp) triggers the transition from 'heating' to 'off'.

The model does not assign these modes, or any steps, to a part. Figure 5 shows the modes and what switches between them.

*Figure 5: Operating modes of the milk frother and what switches between them (state machine diagram).*

## 6. Operational context and stakeholder needs

> **Key points**
>
> - One actor and two use cases.
> - No use case is linked to an action or a mode.
> - One port not connected inside the model.
> - No stakeholders or needs recorded apart from the requirements.

The model names one actor, the user, who takes part in two use cases: make frothed milk (MakeFrothedMilk) and clean the frother (CleanFrother). The only port not connected inside the model is the mains power inlet (mainsIn) on the power base (base); the model does not show what it connects to outside the milk frother. Figure 6 shows the milk frother and its users.

*Figure 6: The milk frother, its users and their goals (context and use case diagram).*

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
- Tie the inputs of the heat balance (heatBalance) to design values: heating power (power), heating time (time), mass of milk heated (mass) and temperature rise (deltaT). Tie the inputs of the foam calculation (foam) to design values: rotational speed (rpm) and frothing time (time).
- Fill in the empty design values (10 of 11 have no value).
- Give the attributes units (0 of 21 have one).

For detailed design, the model states no coordinate systems, units, tolerances, dimensions, materials or margins. Mass properties, mechanical loads, thermal conditions and electrical power values appear only as names without values. It also holds no interface responsibilities, review analyses or verification results. Appendix table G lists these items.

## 8. Model organization

> **Key points**
>
> - Five packages; the root imports two libraries.
> - 17 of 60 key elements have a description.

The model is organized into five packages: requirements, structure, engineering analysis (Parametrics), behavior and traceability (Figure 7).

*Figure 7: How the model is organized into packages (package diagram).*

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
| part | a part is one component inside the system |
| port | a port is a named point on a part's boundary where something crosses |
| attribute | an attribute is a named property, with or without a value |
| requirement | a requirement is a statement the system shall meet |
| verification case | a verification case is a planned check that a requirement is met |
| constraint | a constraint is an equation that values must obey |
| calculation | a calculation computes a result from inputs |
| bound | a bound value is made equal to another value in the model |
| operating mode | an operating mode is a state the system can be in |
| actor | an actor is a person or outside system that takes part in a use case |
| use case | a use case is a goal a user reaches with the system |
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
| controller | controller | part |
| jug capacity | capacity | attribute |
| heat flow | heatFlow | attribute |
| heating interface | heating (in MilkFrother) | interface |
| heat port | HeatPort | port definition |
| heat outlet | coilOut | port |
| heat inlet | heatIn | port |
| drive torque | torque | attribute |
| drive outlet | driveOut | port |
| drive inlet | driveIn | port |
| milk | Milk | item |
| milk volume | volume | attribute |
| milk temperature | temperature | attribute |
| supply voltage | voltage | attribute |
| froth quality | frothQuality | requirement |
| lid | Lid | part definition |
| minimum volume ratio | minVolumeRatio | attribute |
| maximum cycle time | maxCycleTime | attribute |
| maximum surface temperature | maxSurfaceTemp | attribute |
| froth test | FrothTest | verification case |
| heating energy balance | HeatingEnergy | constraint |
| heating power | power | attribute |
| heating time | time (in HeatingEnergy) | attribute |
| mass of milk heated | mass | attribute |
| temperature rise | deltaT | attribute |
| foam ratio formula | FoamRatio | calculation |
| calculated foam ratio | ratio | attribute |
| rotational speed | rpm (in FoamRatio) | attribute |
| frothing time | time (in FoamRatio) | attribute |
| heat balance | heatBalance | constraint use |
| foam calculation | foam | calculation use |
| frother analysis | frotherAnalysis | part |
| foam ratio | foamRatio | attribute |
| frother mode | FrotherStates | state machine |
| off | off | operating mode |
| heating | heating (in FrotherStates) | operating mode |
| frothing | frothing | operating mode |
| cooldown | cooldown | operating mode |
| start pressed | StartPressed | trigger event |
| temperature reached | TempReached | trigger event |
| cycle done | CycleDone | trigger event |
| overheating | OverTemp | trigger event |
| user | User | actor |
| make frothed milk | MakeFrothedMilk | use case |
| clean the frother | CleanFrother | use case |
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

### Table I. About this report

| Item | Detail |
|---|---|
| Model file | milk_frother.sysml (SysML v2 text), source a4758a452d98 |
| Built from | the parser, with no model call, for every count, list, figure and table |
| Analysis checks passed | 4 of 4 (requirements, structure, behavior and packages) |
| Parser warnings | 0 |
| Plain names | 67 set by the researcher, 0 proposed by the model, 0 split from the technical name |
