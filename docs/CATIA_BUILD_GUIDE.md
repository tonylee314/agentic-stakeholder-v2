# Build guide: the milk frother in CATIA Magic (Cameo) 2024x

A step list for recreating `examples/milk_frother.sysml` by hand as a traditional SysML model in CATIA Magic / Cameo Systems
Modeler 2024x. Purpose: a reference model for the advisor, and a possible external baseline for a follow-up study. It is **not**
part of the pilot: the pilot baseline is the SysML Lens Diagrams tab ([STUDY_PROTOCOL.md](STUDY_PROTOCOL.md) section 1).

**This guide was written without running CATIA.** It was not tested in any CATIA or Cameo install. Menu names, dialog labels and
some SysML terms differ between CATIA Magic versions, so every instruction below is generic ("create a Block Definition Diagram in
package Structure") and must be confirmed in your 2024x install. The model content is exact; the clicks are not. The SysML v2
textual import is not assumed, so everything is built by hand.

## How to read this guide

- The model content is taken from `examples/milk_frother.sysml` (read on 2026-11-18). The diagram contents are taken from
  [DIAGRAMS.md](DIAGRAMS.md) and from listing the specs the tool draws for the frother with `sysml_agents.diagrams.list_diagrams` and
  `build_diagram` (a read-only run on 2026-11-18). Where the tool shows a label, this guide gives it exactly, so the Cameo diagram can be
  compared with the Diagrams tab side by side.
- Build in the order of the sections: project and packages, then Structure, Requirements, Behavior, Parametrics, Traceability, then
  the diagrams (section 8). Structure first, because later elements are typed by it.
- Every item is a check box. When all are ticked, use the equivalence check in section 9.
- Names are case sensitive and must match the file letter for letter (for example `MagneticWhisk`, `driveOut`).
- Nothing may be added that the file does not contain: no mass, cost or other attributes, no extra ports, no units (every value
  is typed `Real`).

## Terms: SysML v2 (the file and the tool) and SysML v1 (CATIA Magic)

CATIA Magic 2024x is a SysML v1 tool, so the v2 words in the file map to v1 elements. Confirm the exact names in your version.

| In the file and in SysML Lens (v2) | In CATIA Magic (SysML v1), usual name |
|---|---|
| package | Package |
| `part def` | Block (stereotype `Block`) |
| `part` (usage) | Part Property, typed by a block |
| `port def` | Interface Block (or a Block used as a port type) |
| `port` (usage) | Proxy Port, typed by the interface block. A conjugated port (`~HeatPort`) is a proxy port with conjugated type (the Conjugated option on the port, where your version has one) |
| `in` / `out` attribute inside a port def | Flow Property with direction in or out |
| `item def` | Block (used as an item type) |
| `attribute` with a type | Value Property typed `Real` |
| `attribute def` (no features, an event name) | Block, or a Signal. This guide uses a Block with the stereotype shown as in the file (see section 4) |
| `connect` between ports | Connector between ports in an IBD |
| `interface heating connect ...` | Connector named `heating` (an Interface usage is not needed; if your version has no direct equivalent, name the connector `heating`) |
| `flow of Milk from jug to whisk` | Item Flow on a connector or between the parts, conveying `Milk` |
| `requirement def` / `requirement` | Requirement (SysML v1 has no definition/usage split; see section 5 for how to keep both) |
| `subject frother : MilkFrother` | A property or text on the requirement naming the subject (v1 has no subject; use a Requirement text property or a Dependency) |
| `require constraint { ... }` | A Constraint (constraint expression) owned by the requirement |
| `satisfy R by X` | Satisfy dependency from X to R |
| `verification def` with `objective { verify R }` | Test Case (a Behavior or Block) with a Verify dependency to R |
| `constraint def` | Constraint Block |
| `constraint heatBalance : HeatingEnergy` | Constraint Property typed by the constraint block |
| `calc def` | Constraint Block with the result as an out parameter (v1 has no calc; the expression is the constraint) |
| `bind foam.ratio = foamRatio` | Binding Connector between the parameter and the value property |
| `use case def` / `actor` | Use Case and Actor, with the subject as a block |
| `action def` with `first ... then` | Activity with Actions and Control Flows |
| `state def` with `transition ... accept ...` | State Machine with States and Transitions with a Signal or Change trigger |
| `private import X::*` | Package Import (or a note; see section 7) |

## 1. Create the project and packages

- [ ] Create a new SysML project named `MilkFrotherModel` (use the SysML template your install offers).
- [ ] Rename or create the top package `MilkFrotherModel`. Add the documentation text (the `doc` comment, Documentation field of the
      element) exactly: "System model of a countertop electric milk frother, the design challenge used in the frother_gabm fixation
      study."
- [ ] Create five packages inside it, in this order: `Requirements`, `Structure`, `Parametrics`, `Behavior`, `Traceability`.
- [ ] Documentation of each package:
  - `Requirements`: "Stakeholder and system requirements for the frother."
  - `Structure`: "Physical architecture: definitions (BDD) and the assembled frother (IBD)."
  - `Parametrics`: "Engineering analysis linking power, time and temperature."
  - `Behavior`: "How the frother is used and how it operates."
  - `Traceability`: no documentation (the file has none).

Order note: the file lists Requirements first, but build Structure before Requirements, because the requirements name the
subject `MilkFrother`.

## 2. Structure (package `Structure`)

Types first, then blocks that use them, then `MilkFrother`.

**2a. Port definitions (Interface Blocks)**

- [ ] `PowerPort`: flow property `voltage : Real`, direction `in`.
- [ ] `TorquePort`: flow property `torque : Real`, direction `out`.
- [ ] `HeatPort`: flow property `heatFlow : Real`, direction `out`.

**2b. Item definition**

- [ ] `Milk` (block used as an item): value properties `volume : Real` and `temperature : Real`.

**2c. Blocks with their attributes and ports**

- [ ] `Controller`. Documentation: "Microcontroller that runs the frothing modes and the thermal cut-off." Value property
      `targetTemp : Real` (no default value).
- [ ] `Jug`. Documentation: "Removable stainless steel jug that holds the milk." Value property `capacity : Real` with default value
      `0.3`. Proxy port `heatIn`, typed by `HeatPort`, **conjugated**.
- [ ] `MagneticWhisk`. Documentation: "Whisk driven through the jug wall by a magnetic coupling." Proxy port `driveIn`, typed by
      `TorquePort`, **conjugated**. Value property `rpm : Real` (no default value).
- [ ] `Lid`. Documentation: "Insulated lid that limits spills and heat loss." No properties.
- [ ] `PowerBase`. Documentation: "Mains-connected base with the controller and induction coil." Proxy ports `mainsIn : PowerPort`,
      `coilOut : HeatPort`, `driveOut : TorquePort` (not conjugated). Part property `controller : Controller`.

Direction note: the file writes no direction on any port. The tool shows a port's direction from its port definition: all
`in` features give `in`, all `out` give `out`, and conjugation flips it. So in the diagrams: `mainsIn` in, `coilOut` out, `driveOut`
out, `heatIn` in (conjugate of out), `driveIn` in (conjugate of out). Cameo shows direction on a proxy port by the flow property
of its type; check that the arrows agree with this list.

**2d. The system block `MilkFrother`**

- [ ] `MilkFrother`. Documentation: "The system of interest." Value properties `foamRatio : Real`, `cycleTime : Real`,
      `surfaceTemp : Real` (no default values).
- [ ] Part properties: `base : PowerBase`, `jug : Jug`, `whisk : MagneticWhisk`, `lid : Lid`.
- [ ] Connector `heating` between `base.coilOut` and `jug.heatIn` (create it in the IBD of `MilkFrother`, section 8).
- [ ] Connector between `base.driveOut` and `whisk.driveIn`. It has no name in the file; leave it unnamed.
- [ ] Item flow of `Milk` from `jug` to `whisk`, conveying `Milk` (an item flow on a connector between the two parts, or the nearest
      equivalent in your version).
- [ ] `PowerBase.mainsIn` is **not** connected to anything. Leave it so (the file has no connector for it).

## 3. Requirements (package `Requirements`)

SysML v1 has one Requirement element, not a definition plus usage. To keep both facts, build the four usages as Requirements and
record the definition name in the requirement's name or in a Dependency, as you prefer. Confirm in your version whether it
allows a typed requirement (some versions allow a requirement to be typed by another requirement); if it does, create the
definitions and type the usages. The tool shows `name : Definition` in the header of each requirement box, for example
`frothQuality : FrothQualityReq`, so match that.

- [ ] Definitions (or the nearest equivalent), each with the statement text:
  - `FrothQualityReq`: text "Milk shall be frothed to at least double its volume." Property `minVolumeRatio : Real = 2.0`.
    Constraint `frother.foamRatio >= minVolumeRatio`. Subject `frother : MilkFrother`.
  - `CycleTimeReq`: text "A full frothing cycle shall complete within 120 s." Property `maxCycleTime : Real = 120.0`. Subject
    `frother : MilkFrother`.
  - `SurfaceTempReq`: text "Outer surface temperature shall stay below 45 C for safe handling." Property `maxSurfaceTemp : Real =
    45.0`. Subject `frother : MilkFrother`.
  - `CleanabilityReq`: text "The jug and whisk shall be removable for washing." No property. Subject `frother : MilkFrother`.
- [ ] Usages: `frothQuality : FrothQualityReq`, `cycleTime : CycleTimeReq`, `surfaceTemp : SurfaceTempReq`,
      `cleanability : CleanabilityReq`.

Do not give `CleanabilityReq` an attribute. Cameo gives each requirement an Id property; the file has no such id, so leave it empty
or hide it on the diagram.

## 4. Behavior (package `Behavior`)

- [ ] Block `User` (no documentation, no properties).
- [ ] Use case `MakeFrothedMilk`, documentation "The user prepares hot frothed milk for a drink.", subject `frother : MilkFrother`,
      actor `user : User`.
- [ ] Use case `CleanFrother` (no documentation), subject `frother : MilkFrother`, actor `user : User`.
- [ ] Activity `Froth` with four actions `fillJug`, `selectMode`, `heatAndSpin`, `serve`, and control flows `fillJug` to
      `selectMode`, `selectMode` to `heatAndSpin`, `heatAndSpin` to `serve`. The file has no start or final node on it: do not add
      one (the tool draws none).
- [ ] State machine `FrotherStates` with states `off`, `heating`, `frothing`, `cooldown`; an initial pseudostate with a transition
      to `off`; transitions: `off` to `heating` on `StartPressed`; `heating` to `frothing` on `TempReached`; `frothing` to
      `cooldown` on `CycleDone`; `cooldown` to `off` (no trigger); `heating` to `off` on `OverTemp`.
- [ ] The four trigger events as Signals or blocks named `StartPressed`, `TempReached`, `CycleDone`, `OverTemp` (no
      properties). In the file they are `attribute def`s. If you use Signals, note the difference; if you use blocks, give them
      a stereotype or a note saying "attribute def" so the Behavior BDD (section 8) can show it as the tool does.

## 5. Parametrics (package `Parametrics`)

- [ ] Constraint block `HeatingEnergy`: parameters `power : Real`, `time : Real`, `mass : Real`, `deltaT : Real` (all input), and the
      expression `power * time == mass * 3900 * deltaT`. No documentation.
- [ ] Constraint block for the calc `FoamRatio`: input parameters `rpm : Real` and `time : Real`, output parameter `ratio : Real`, and
      the expression `ratio = 1 + 0.0004 * rpm * time / 60` (the file writes `return ratio : Real = 1 + 0.0004 * rpm * time / 60`).
      Mark it as a calc (a note or stereotype) so it matches the tool's `calc` block.
- [ ] Block `frotherAnalysis`, a part typed by `MilkFrother` (`frotherAnalysis : MilkFrother`; in v1, a block that specializes or
      a part property of a context block), with a constraint property `heatBalance : HeatingEnergy` and a constraint property
      `foam : FoamRatio`.
- [ ] Binding connector between the parameter `foam.ratio` and the value property `foamRatio`. `heatBalance` is not bound to
      anything; leave it so.

## 6. Traceability (package `Traceability`)

- [ ] Satisfy `Requirements::frothQuality` by `Structure::MilkFrother`.
- [ ] Satisfy `Requirements::cycleTime` by `Structure::MilkFrother`.
- [ ] Satisfy `Requirements::surfaceTemp` by `Structure::Lid`.
- [ ] No satisfy for `cleanability`.
- [ ] Verification `FrothTest` (a Test Case), documentation "Measure foam volume after one cycle with 200 ml whole milk.", with a
      Verify relation to `frothQuality`. Its objective is `verify frothQuality`. No verification for `cycleTime`, `surfaceTemp` or
      `cleanability`.

## 7. Imports

The file imports the standard libraries `ScalarValues::*` and `ISQ::*`. Nothing from them is used except the type `Real`.

- [ ] Use the SysML primitive type `Real` from your template for every `Real` above.
- [ ] Optionally add a Package Import from `MilkFrotherModel` to a package named `ScalarValues` and one named `ISQ`, so the package
      diagram can show two dashed import arrows to two external packages, as the tool does. If your template already imports
      these libraries under other names, show them with those names and note the difference.

## 8. The diagrams, one section per type

Each diagram below lists what the Diagrams tab draws for the frother (from the specs), so the Cameo diagram can match. The tab
draws exactly these diagram ids: the catalog is REQ 1, UC 1, ACT 1, SD 0, STM 1, BDD 2, IBD 2, PAR 1, PKG 1. SD is not applicable
(the file has no messages). Create each diagram in the package named, using your version's "create diagram" command for that type.
Layout does not matter; names, compartments and labels do.

**8.1 REQ (requirement diagram), in package `Requirements`.** Frame name `Requirements`.

- Four requirement boxes: `frothQuality : FrothQualityReq`, `cycleTime : CycleTimeReq`, `surfaceTemp : SurfaceTempReq`,
  `cleanability : CleanabilityReq`, each with its statement text.
- Compartments: attributes `minVolumeRatio : Real = 2.0` (frothQuality), `maxCycleTime : Real = 120.0` (cycleTime),
  `maxSurfaceTemp : Real = 45.0` (surfaceTemp), none on cleanability; constraints `frother.foamRatio >= minVolumeRatio` (frothQuality
  only); subject `frother : MilkFrother` on all four.
- Blocks `MilkFrother` (documentation "The system of interest.") and `Lid` (documentation "Insulated lid that limits spills and heat
  loss.") with stereotype part def, and `FrothTest` with stereotype verification def, documentation and an objective compartment
  `verify frothQuality`.
- Relations: satisfy `MilkFrother` to `frothQuality`; satisfy `MilkFrother` to `cycleTime`; satisfy `Lid` to `surfaceTemp`; verify
  `FrothTest` to `frothQuality`. Nothing points to `cleanability`.

**8.2 UC (use case diagram), in package `Behavior`.** Frame name `Behavior`.

- A subject boundary labelled `frother : MilkFrother` containing the use cases `MakeFrothedMilk` (documentation "The user prepares hot
  frothed milk for a drink.") and `CleanFrother`.
- An actor `user : User` outside the boundary, with an association line to each use case.

**8.3 ACT (activity diagram), owner `Froth`.** Frame name `Froth`.

- Actions `fillJug`, `selectMode`, `heatAndSpin`, `serve`, with succession arrows `fillJug` to `selectMode` to `heatAndSpin` to `serve`.
  No start node and no done node.

**8.4 STM (state machine diagram), owner `FrotherStates`.** Frame name `FrotherStates`.

- States `off`, `heating`, `frothing`, `cooldown`; an initial node with an arrow into `off`.
- Transition labels: `off` to `heating` `StartPressed`; `heating` to `frothing` `TempReached`; `frothing` to `cooldown` `CycleDone`;
  `cooldown` to `off` no label; `heating` to `off` `OverTemp`. No guards, no effects.

**8.5 BDD, Structure (block definition diagram), in package `Structure`.** Frame name `Structure`. Ten blocks.

- Port definitions with stereotype port def: `PowerPort` (values `in voltage : Real`), `TorquePort` (`out torque : Real`), `HeatPort`
  (`out heatFlow : Real`).
- `Milk` with stereotype item def and values `volume : Real`, `temperature : Real`.
- Part defs: `PowerBase` (documentation; parts `controller : Controller`; ports `in mainsIn : PowerPort`, `out coilOut : HeatPort`,
  `out driveOut : TorquePort`), `Controller` (documentation; values `targetTemp : Real`), `Jug` (documentation; values `capacity :
  Real = 0.3`; ports `in heatIn : ~HeatPort`), `MagneticWhisk` (documentation; values `rpm : Real`; ports `in driveIn :
  ~TorquePort`), `Lid` (documentation), `MilkFrother` (documentation; values `foamRatio : Real`, `cycleTime : Real`,
  `surfaceTemp : Real`; parts `base : PowerBase`, `jug : Jug`, `whisk : MagneticWhisk`, `lid : Lid`).
- Composition arrows (filled diamond at the whole): `PowerBase` to `Controller` labelled `controller`; `MilkFrother` to `PowerBase`
  `base`, to `Jug` `jug`, to `MagneticWhisk` `whisk`, to `Lid` `lid`.

**8.6 BDD, Behavior, in package `Behavior`.** Frame name `Behavior`. Five blocks: `User` (part def) and the four events
`StartPressed`, `TempReached`, `CycleDone`, `OverTemp` with stereotype attribute def. No relations.

**8.7 IBD, MilkFrother (internal block diagram), owner `MilkFrother`.** Frame name `MilkFrother`.

- Parts `base : PowerBase` with ports `mainsIn : PowerPort`, `coilOut : HeatPort`, `driveOut : TorquePort`; `jug : Jug` (value
  `capacity : Real = 0.3`) with port `heatIn : ~HeatPort`; `whisk : MagneticWhisk` (value `rpm : Real`) with port `driveIn :
  ~TorquePort`; `lid : Lid`.
- Port squares on the part borders; the conjugated ports `heatIn` and `driveIn` drawn hollow; direction arrows as in the direction
  note of section 2c. The tool also lists the ports in a `ports` compartment on each part.
- Connectors: `base.coilOut` to `jug.heatIn` labelled `heating`; `base.driveOut` to `whisk.driveIn`, no label.
- Item flow from `jug` to `whisk` labelled `Milk`.
- `base.mainsIn` has no connector.

**8.8 IBD, PowerBase, owner `PowerBase`.** Frame name `PowerBase`.

- Part `controller : Controller` with value `targetTemp : Real`.
- Ports on the diagram frame, labelled `mainsIn : PowerPort` (in), `coilOut : HeatPort` (out), `driveOut : TorquePort` (out). No
  connectors.

**8.9 PAR (parametric diagram), owner `frotherAnalysis`.** Frame name `frotherAnalysis : MilkFrother`.

- Constraint `heatBalance : HeatingEnergy` with the expression `power * time == mass * 3900 * deltaT` and parameters `power : Real`,
  `time : Real`, `mass : Real`, `deltaT : Real` (all input).
- Calc `foam : FoamRatio` with the expression `ratio = 1 + 0.0004 * rpm * time / 60` and parameters `rpm : Real`, `time : Real`
  (inputs), `ratio : Real` (output).
- Value property `foamRatio`; a binding from `ratio` to `foamRatio`.

**8.10 PKG (package diagram), the whole model.** Frame name `Model`.

- Package `MilkFrotherModel` (documentation) containing: `Requirements` (documentation; requirement def `FrothQualityReq`,
  `CycleTimeReq`, `SurfaceTempReq`, `CleanabilityReq`; requirement `frothQuality`, `cycleTime`, `surfaceTemp`, `cleanability`),
  `Structure` (documentation; port def `PowerPort`, `TorquePort`, `HeatPort`; item def `Milk`; part def `PowerBase`, `Controller`,
  `Jug`, `MagneticWhisk`, `Lid`, `MilkFrother`), `Parametrics` (documentation; constraint def `HeatingEnergy`; calc def `FoamRatio`;
  part `frotherAnalysis`), `Behavior` (documentation; part def `User`; use case def `MakeFrothedMilk`, `CleanFrother`; action def
  `Froth`; state def `FrotherStates`; attribute def `StartPressed`, `TempReached`, `CycleDone`, `OverTemp`), `Traceability`
  (verification def `FrothTest`; relations `satisfy frothQuality by MilkFrother`, `satisfy cycleTime by MilkFrother`, `satisfy
  surfaceTemp by Lid`, `verify frothQuality by FrothTest`).
- External packages `ScalarValues` and `ISQ`, with dashed import arrows from `MilkFrotherModel`.
- In Cameo, the member lists are the package's content shown as compartments, or the Containment tree; the relation lines
  are the Satisfy and Verify dependencies listed in the `relations` compartment of the tool's `Traceability` box.

**8.11 SD (sequence diagram): not applicable.** The file has no messages, and the tool shows the Sequence entry greyed
("not in this model"). Do not create one.

**Extras the tool adds that need no model element.** A Requirements table (the trace table with a status filter) and a Containment
tree. In Cameo, use a Requirements table and the model Containment tree for the same views.

## 9. Final equivalence check

- [ ] Walk through Appendix A of [STUDY_PROTOCOL.md](STUDY_PROTOCOL.md). Its "In the file" column is the checklist for the model, and
      its "Drawn in" column names the diagram and compartment to look at; replace "diagrams of the tool" with "your Cameo
      diagrams" and tick each row.
- [ ] Nothing extra: no mass, cost, service life or operating-voltage attribute, no `Real` units, no extra ports, parts, states,
      requirements or relations.
- [ ] Documentation text is on exactly the elements listed in Appendix A and on no others.
- [ ] Compare each diagram in section 8 with the same entry of the Diagrams tab (open SysML Lens with the milk frother loaded). A
      difference in layout is fine; a difference in a name, a type, a value, a direction or a relation is not.
- [ ] Save the project read-only if it will be shown to participants of a later study.

What this guide could not confirm: the exact menus, whether your version types a requirement by another requirement, how it
shows conjugated ports and port direction, whether it has a Calc element, and whether `interface heating` maps to an Interface
usage. Resolve these in the install before relying on the result, and note the choices made in the project.
