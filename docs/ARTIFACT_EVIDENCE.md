# Artifact evidence base for the role Final Reports

Evidence for the fixed-format Final Report per role (mechanical engineer ME, project manager PM, systems engineer SE).
Compiled 2026-11-15 for WP2. Feeds WP3 (`docs/REPORT_SPEC.md` and the persona files).

## How to read this file

- Every claim about what a document contains cites a source ID (S01 to S29) and the section, appendix, table or page used.
  The register in section 1 gives the URL and a confidence tag for each source.
- Confidence tags: **read** (opened and read, PDFs extracted to text and searched locally; HTML pages read through a page
  fetch), **abstract** (abstract, scope, TOC or preview only), **secondary** (vendor page, tutorial or third-party guide).
- Fill codes in the mapping tables: **Model** (a parser-built table can fill it), **Partial** (only some columns, or only
  if the model states the data), **Gap** (cannot be filled from a model; list it as a gap in the report).
- Page numbers are the printed page numbers of the document unless marked "PDF p.".
- Search queries used generic terms only. Nothing from the project was sent to any outside service.
- Quotes are limited to one short phrase per source. Everything else is paraphrased.

## 0. What the evidence says in one screen

| # | Finding | Sources | Effect on the report |
|---|---|---|---|
| 1 | The NASA verification matrix has one row per "shall" and columns for method (analysis, inspection, demonstration, test), success criteria, facility, phase, performing organization and results. | S01 App D p.202 | SE traceability table should carry a verification method column. A model can fill ID, text, satisfy and verify links only. The other columns are gaps. |
| 2 | Interface documents (IRD, ICD, IDD, ICP) are organized by interface type: mass properties, structural, fluid, electrical power, signal, software and data, environments. They also hold responsibilities, coordinate systems, units and tolerances. | S01 6.3.1.3 p.137, App L pp.236-238 | ME "physical data the model lacks" should use this list as its checklist. |
| 3 | PDR and CDR criteria ask for margins (mass, power), interface maturity, TBD and TBR counts, trade studies, loads, stress and thermal analyses. | S02 Tables G-6, G-7; S05 PDR, CDR criteria; S07 3.4 | Only interfaces, TBD and TBR (if marked), requirement flow-down and any modeled margins can come from a model. |
| 4 | NASA tracks requirement, interface and verification trends and mass and power margin as leading indicators. Trends need two points in time. | S03 App H p.120; S04 p.169; S01 App J 7.4 p.231 | A single-model PM report can show a snapshot only. Trends need the planned model diff (R3). |
| 5 | A risk register needs likelihood, consequence, owner, WBS or schedule link and dates. A model has none of these. | S08 2.3.4 pp.21-23 | PM "ranked gaps" must not be called risks and must not show likelihood or consequence. |
| 6 | A NASA paper maps required review products to SysML elements and gives model-completeness questions (parent or child per requirement, allocation to structure, interfaces typed with units, function per element). | S06 Tables 17-29 | Direct basis for the SE model-quality checklist and for "which model content fills this". |
| 7 | SysML v2 defines eight standard views (general, interconnection, action flow, state transition, sequence, geometry, grid, browser) and no role-specific viewpoints. The grid view covers tables and relationship matrices. | S10 | Role views are our own viewpoints. ISO 42010 gives the vocabulary to record them. |
| 8 | Interviews report that models are too abstract for non-experts, that views are built for engineers, and that modelers translate by hand. No source says what the ME or PM can leave out. | S17, S23 | Premise confirmed. The persona "Leave out" lists are design judgment, to be tested in the pilot. |
| 9 | Explanations are contrastive, selected, causal and social. A seven-item goodness checklist exists. | S15 1.2 p.6; S16 App A | Supports a three-sentence bottom line, cause-based "why it matters", and the trust line. |
| 10 | The N2 diagram is not in the current NASA handbook. Appendix F was removed and points to other guidance. | S01 App F p.205 | Do not cite N2. Use an interface matrix (part by part), which the SysML v2 grid view supports. |

## 1. Source register

| ID | Source | URL | Tag | Used for |
|---|---|---|---|---|
| S01 | NASA Systems Engineering Handbook, NASA/SP-2016-6105 Rev2 (2017). | https://www.nasa.gov/sites/default/files/atoms/files/nasa_systems_engineering_handbook_0.pdf | read | App D, E, I, J, L; 4.2 Table 4.2-2; 6.3; 6.7 |
| S02 | NASA NPR 7123.1D, SE Processes and Requirements (effective 2023-07-05, Change 2), Appendix G. | https://explorers.larc.nasa.gov/APSMEX25/SMEX/pdf_files/NASA02_NPR_7123_1D.pdf (NODIS printout; authoritative host is nodis3.gsfc.nasa.gov, not opened) | read | PDR and CDR entrance and success criteria |
| S03 | NASA NPR 7120.5F, Space Flight Program and Project Management Requirements, Appendix H (project plan template). Cover shows expiry 2026-08-03; successor not checked. | https://explorers.larc.nasa.gov/APSMEX26/SMEX/pdf_files/NASA01_NPR_7120_5F.pdf | read | Project plan sections, leading indicators |
| S04 | NASA Space Flight Program and Project Management Handbook, NASA/SP-20220009501 (May 2022). | https://ntrs.nasa.gov/api/citations/20220009501/downloads/PM%20Handbook_June%202024.pdf (record: https://ntrs.nasa.gov/citations/20220009501) | read | Leading indicators, margins, status meetings |
| S05 | GSFC-STD-1001A, Criteria for Flight and Flight Support Systems Lifecycle Reviews (2009, revalidated 2020). | https://standards.nasa.gov/sites/default/files/standards/GSFC/A/0/gsfc-std-1001-a_extension_04-01-2020.pdf | read | PDR and CDR criteria by discipline |
| S06 | Parrott and Weiland, "Using MBSE to Provide Artifacts for NASA Project Life-cycle and Technical Reviews", AIAA 2017, NTRS 20170009965. | https://ntrs.nasa.gov/api/citations/20170009965/downloads/20170009965.pdf | read | Review product to SysML element mapping and model validation questions |
| S07 | DoD Systems Engineering Guidebook (cover date December 2021, file named 2022). | https://www.cto.mil/wp-content/uploads/2023/06/SE-Guidebook-2022.pdf | read | 3.4 PDR; TPMs; RTM; digital engineering |
| S08 | DoD Risk, Issue, and Opportunity Management Guide (September 2023, Change 2.2). | https://www.cto.mil/wp-content/uploads/2023/11/RIO-2023-2-2.pdf | read | 2.3.4 risk register |
| S09 | SEBoK v2.14: "Systems Engineering and Project Management" (Part 6) and "Relationships between Systems Engineering and Project Management". | https://sebokwiki.org/wiki/Systems_Engineering_and_Project_Management ; https://sebokwiki.org/wiki/Relationships_between_Systems_Engineering_and_Project_Management | read | PM and SE relationship, planning documents |
| S10 | OMG SysML v2 release repository: `StandardViewDefinitions.sysml` and `Views.sysml` (Systems Library). | https://raw.githubusercontent.com/Systems-Modeling/SysML-v2-Release/master/sysml.library/Systems%20Library/StandardViewDefinitions.sysml ; .../Views.sysml | read | Standard view list |
| S11 | OMG SysML v2.0 specification landing page (formal, September 2025). The language PDF itself was not opened. | https://www.omg.org/spec/SysML/2.0 | abstract | Status of the standard |
| S12 | ISO/IEC/IEEE 42010:2022 Architecture description. Contents taken from the publisher preview (TOC, foreword, introduction) only. The ISO page returned 403. | https://cdn.standards.iteh.ai/samples/74393/fc7b7f103d8446a4b87a3261e31370d3/ISO-IEC-IEEE-42010-2022.pdf | abstract | Stakeholders, concerns, viewpoints, views |
| S13 | MagicGrid, Dassault page and No Magic documentation page (high-level text only). | https://discover.3ds.com/magicgrid-book-of-knowledge ; https://docs.nomagic.com/x/b4QtCQ | abstract | Grid of viewpoints and aspects |
| S14 | University tutorial, "Module 7: MagicGrid" (3 by 4 grid detail). Not the official book. | https://wrwei.github.io/tutorials/mbse/MBSE_Module7_MagicGrid_EN.html | secondary | Cell examples only |
| S15 | Miller, "Explanation in artificial intelligence: insights from the social sciences", Artificial Intelligence 267 (2019). | https://arxiv.org/abs/1706.07269 (PDF: https://arxiv.org/pdf/1706.07269) | read | Four findings, section 1.2 |
| S16 | Hoffman, Mueller, Klein, Litman, "Metrics for Explainable AI: Challenges and Prospects", arXiv 2018. | https://arxiv.org/abs/1812.04608 (PDF: https://arxiv.org/pdf/1812.04608) | read | App A goodness checklist, satisfaction scale |
| S17 | Forster et al., "Navigating viewpoints in MBSE: challenges, potential and pathways for stakeholder participation in industry", Proc. Design Society 5 (ICED25), 2025, pp.2531-2540. Eight interviews. | https://www.cambridge.org/core/product/FA05CAF3AEE12AB9D1C1E6904972E6B0/core-reader | read | Non-modeler barriers |
| S18 | Vogelsang et al., "Should I Stay or Should I Go? Forces that Drive and Prevent MBSE Adoption in the Embedded Systems Industry", PROFES 2017. 20 interviews. | https://arxiv.org/abs/1709.00266 | read | Adoption forces |
| S19 | Gustavsson, Enoiu, Carlson, "Model-Based System Engineering Adoption in the Vehicular Systems Domain", FedCSIS 2022. 12 interviews. | https://annals-csis.org/Volume_30/drp/47.html | read | Adoption reasons and barriers |
| S20 | McDermott, Salado, Van Aken, Henderson, "A Framework to Categorize the Benefits and Value of Digital Engineering", NPS SYM-AM-21-068 (2021). | https://www.dair.nps.edu/bitstream/123456789/4375/1/SYM-AM-21-068.pdf | read | Benefit categories and outcome metrics |
| S21 | Henderson and Salado, "Value and benefits of MBSE: Evidence from the literature", Systems Engineering 24(1), 2021, DOI 10.1002/sys.21566. | https://experts.arizona.edu/en/publications/value-and-benefits-of-model-based-systems-engineering-mbse-eviden/ | abstract | Strength of MBSE value evidence |
| S22 | McDermott et al., "Benchmarking the Benefits and Current Maturity of MBSE across the Enterprise", SERC-2020-SR-001 (2020). Metadata only; the PDF could not be retrieved. | https://segoldmine.ppi-int.com/node/72243 | abstract | Survey design (240 respondents) |
| S23 | Kamburjan and Cederbladh, "Explaining Model-Based Systems Engineering: Towards a Semiotic Perspective", INCOSE IS 2025, DOI 10.1002/iis2.70070. | https://researcher.itu.dk/da/publications/explaining-model-based-systems-engineering-towards-a-semiotic-per/ | abstract | Why diagrams are hard to read |
| S24 | Albers and Zingel, "Challenges of MBSE: A Study towards Unified Term Understanding and the State of Usage of SysML", 2013. | https://www.springerprofessional.de/en/challenges-of-model-based-systems-engineering-a-study-towards-un/3901042 | abstract | General SysML difficulty only |
| S25 | SAE J1739_202101, Potential FMEA including design FMEA, FMEA-MSR and process FMEA. Scope text only. | https://saemobilus.sae.org/content/j1739_202101/ | abstract | Existence and scope of DFMEA standard |
| S26 | PMI, PMBOK Guide Seventh Edition public FAQ. | https://www.pmi.org/-/media/pmi/documents/public/pdf/pmbok-standards/pmbok-guide-external-faq.pdf | abstract | Structure of the guide only |
| S27 | No Magic, Cameo Collaborator for Teamwork Cloud datasheet (2018). Vendor marketing. | https://www.3ds.com/fileadmin/PRODUCTS-SERVICES/CATIA/NoMagic/pdf/cameo-collaborator-for-twc.pdf | secondary | What non-modelers are given today |
| S28 | SAIC, Digital Engineering Validation Tool page. Vendor page. | https://www.saic.com/digital-engineering-validation-tool | secondary | Model-quality rule precedent |
| S29 | Reliamag, "How to Perform FMEA" (updated 2026-05-02). Third-party guide. | https://reliamag.com/guides/how-to-perform-fmea/ | secondary | AIAG-VDA seven steps |

Totals: 29 sources registered. 16 read, 9 abstract only, 4 secondary.

## 2. Basis for role-specific views

| Concept | What the source says | Source and place | Use in the report |
|---|---|---|---|
| Stakeholders and concerns | An architecture description identifies stakeholders and their concerns. The standard has clauses for identifying stakeholders (6.2), perspectives (6.3), concerns (6.4) and aspects (6.5). | S12 TOC, clause 6 | Each persona file records the reader (stakeholder) and the decisions they make (concerns). |
| Viewpoint and view | Viewpoints (6.6) specify how views (6.7) are built. Views are made of view components (6.8). Model kinds govern model-based components (clause 8). | S12 TOC clauses 5.2.7, 5.2.8, 6.6 to 6.8, 8 | The shared skeleton is the architecture description. A role section list is a viewpoint. A generated report is a view. |
| Purpose of descriptions | Descriptions improve communication and cooperation among parties. Document-centric and model-based techniques are both allowed. | S12 Introduction | Supports a generated document as a legitimate view of a model. |
| Correspondences | The standard records relations between description elements to keep consistency (6.9). | S12 TOC 6.9 | Matches the cross-view consistency findings in the SE section. |
| SysML v2 views | Eight view definitions: general, interconnection, action flow, state transition, sequence, geometry, grid, browser. The grid view generalizes tabular and relationship matrix views. | S10 StandardViewDefinitions | Report tables correspond to: interconnection or grid (interfaces), grid (traceability), state transition and action flow (behavior), browser (package organization). |
| SysML v2 viewpoints | The Views library defines a base for viewpoint checks tied to stakeholder concerns. It defines no stakeholder or concrete role viewpoints. | S10 Views.sysml | No standard role viewpoint exists to reuse. The role sections are a project contribution. |
| MagicGrid | A grid of viewpoints and aspects, each cell an artifact to deliver. A tutorial describes three rows (problem, solution, implementation) by four columns (requirements, structure, behavior, parametrics). | S13; S14 (secondary) | Confirms the four pillars. Cell detail is not from the official book. |
| What non-modelers get today | A vendor web viewer offers a wiki-style document view for people who do not know modeling languages, plus comments. | S27 | Precedent for a document view. Vendor claims only, no evaluation found. |
| Models used to produce review products | SysML models can contain or generate most required review products; the review boards, project managers and lead SEs are named audiences. | S06 abstract and Introduction | Supports generating the report from the model. |
| Explanation selection | Explanations are contrastive, selected, causal and social. | S15 1.2 p.6 | See section 6. |

## 3. Systems engineer

### 3.1 Documents the role produces or relies on

| Document | Typical sections or fields (from source) | Source |
|---|---|---|
| Requirements verification matrix | Requirement number, document, paragraph, shall statement, verification success criteria, verification method (analysis, inspection, demonstration, test), facility or lab, phase, acceptance requirement flag, preflight acceptance flag, performing organization, results. Only "shall" requirements. | S01 App D, Table D-1, pp.201-202 |
| Requirements traceability matrix | All requirements in the system performance specification, their decomposition, derivation and allocation history, rationale for entries and changes. Traceable to and from user needs. | S07 Requirements Management, p.111 |
| Requirement metadata | ID, rationale, traced from, owner, verification method, verification lead, verification level. | S01 Table 4.2-2, p.59 |
| Interface requirements and control documents | IRD, ICD, IDD and ICP are the named types. They are baselined under configuration management. | S01 6.3.1.3, p.137 |
| Interface requirements document outline | Purpose, precedence, responsibility and change authority; applicable documents; interface description and responsibilities; coordinate systems; units and tolerances; requirements by type (mass, structural, fluid, power, signal, software and data, environments). | S01 App L, pp.236-238 |
| Verification and validation plan | Introduction; system description (requirements flow-down, architecture, end-item architectures); verification and validation methods; per end item activities; system integration; certification. The requirement verification matrix is its Appendix C. | S01 App I, from p.216 |
| SEMP | Includes technical performance measures (7.4), compliance matrices (9.0), integration with the project plan (8.0). | S01 App J, pp.231-232 |
| Review entrance and success criteria | PDR and CDR product lists and criteria, for example flow-down of verifiable requirements, traceability to parent requirements, interface definition, TBD and TBR identified, margins. | S02 Tables G-6 (pp.81-84), G-7 (pp.85-87) |
| Review criteria by discipline | System design and demonstration, safety and mission assurance, management, with numbered criteria (for example PDR-4 on ICDs and TBD or TBR items). | S05 Section 5.0 and Appendix A |
| Technical review reports and minutes | Results, recommendations and actions against the review success criteria. | S01 6.7.1.3, p.160 |
| Model validation questions | For requirements: parent or child present, allocation to structure, information fit for maturity. For architecture: decomposition depth, right components, a function per element. For interfaces: identified, typed, units. | S06 Tables 19, 22, 29 |
| Model-quality rule set | A rule set that enforces language and style on Cameo or MagicDraw models. Rule list not opened. | S28 (secondary) |
| What non-modelers receive | Web viewer with model view and document view, comment and review workflow. | S27 (secondary) |

### 3.2 Mapping: source section to Final Report section

Report section names follow the WP3 proposal for the SE.

| Source document section | Proposed Final Report section | Model content that can fill it | Fill |
|---|---|---|---|
| S01 Table D-1 columns: ID, shall text, verification method | Full traceability matrix with orphans | Requirement id and text; satisfy links (to parts); verify links (to verification elements); orphan flags (no satisfy, no verify). Method only if the verify target states one. | Partial |
| S01 Table D-1 columns: source document and paragraph, success criteria, facility, phase, performing organization, results | Traceability matrix (columns listed as "not in model") | Not in a model unless the author wrote them as attributes or comments. | Gap |
| S07 RTM p.111: traced to and from needs | Traceability matrix, "needs" column | Stakeholder needs only if modeled as requirements. Parent and child links if modeled (derive, refine, containment). | Partial |
| S07 RTM p.111: allocation history and rationale | Traceability matrix, notes | Rationale only if present as documentation text. Allocation history needs model versions. | Gap |
| S01 Table 4.2-2: owner, verification lead, verification level | Traceability matrix | Not standard model content. List as gap. | Gap |
| S01 6.3.1.3 and App L: interface description, by interface type | Interface inventory and port checks | Ports, connections, interface definitions, item flows with types and units (S06 Tables 28, 29). Unconnected ports. Ports with no flow typed. | Model |
| S01 App L: responsibilities, coordinate systems, tolerances, loads, environments, change authority | Interface inventory, "not in model" list | Not in a model unless attributes exist. | Gap |
| S06 Table 29: are all interfaces identified, typed, with units | Interface inventory and port checks | Check ports have a connection, a typed flow and units. Matches the parser's data. | Model |
| S01 App I: system architecture, requirements flow-down, verification methods | Cross-view consistency findings | Flow-down completeness (requirements with parts, parts with requirements). Facilities, pedigree, schedules are not in a model. | Partial |
| S02 Table G-6 success criteria 2 and 3: flow-down complete, requirements traceable to parent | Cross-view consistency findings | Orphans and unallocated requirements. | Model |
| S02 Table G-6 success criterion 5: interface definition consistent with maturity | Interface inventory and port checks | Share of ports connected and typed. A proxy only. | Partial |
| S02 Table G-6 success criterion 13: TBD and TBR identified | Model-quality checklist | Only if the model marks placeholders (for example undefined attribute values). Otherwise a count of attributes without values. | Partial |
| S02 Table G-6 items on cost, schedule, risk, safety, procurement, security | Not in the model, gaps | None. | Gap |
| S06 Table 19 and 22: parent or child, allocation, function per element | Model-quality checklist | Requirements without parent or child; requirements not allocated; parts with no action or requirement. | Model |
| S10 grid view | Traceability matrix layout | A relationship matrix of requirement by part and requirement by verification. | Model |
| S10 state transition and action flow views | Behavior: states, transitions, triggers, unreachable states, use case links | States, transitions, triggers, guards, actions, use cases. Unreachable states and dead ends from graph analysis. | Model |
| S10 browser view | Package organization | Package tree, element counts per package, elements outside a package. | Model |
| S12 clause 6.9 (correspondences) | Cross-view consistency findings | Disagreements between pillars (for example a part with a requirement but no connection). | Model |
| S28 language and style rules (rule list not read) | Model-quality checklist | Naming, documentation and structure checks that a parser can run. The rule set targets another language and tool. | Partial |
| S01 6.7.1.3 and S05: review minutes and action items | Recommended model edits, next actions | Actions are proposed from findings. Minutes and action status are not in a model. | Gap |

### 3.3 What the SE does not need or finds overwhelming

| Statement | Source | Strength |
|---|---|---|
| Modeling engineers spend effort translating models for other stakeholders by hand. This is the burden the tool targets. | S17 Sections 4.3.2, 5.1 | Interviews, n=8 |
| SysML has a steep learning curve and views are engineer-oriented. | S17 Sections 4.1, 4.3.3 | Interviews, n=8 |
| A graphic can be read through the domain or through the notation, and the two readings interfere. | S23 abstract | Theory paper, abstract only |
| No source says what an SE would leave out of a model summary. The SE is the model owner, so the "Leave out" list for the SE is mostly empty by design. | none found | Gap |

## 4. Mechanical engineer

### 4.1 Documents the role produces or relies on

| Document | Typical sections or fields (from source) | Source |
|---|---|---|
| Interface control document or drawing | Same outline as the IRD in S01 App L. The mechanical content is mass properties, structural and mechanical (attachment, stiffness, latching, mechanisms), fluid, coordinate systems, units and tolerances, structural loads, vibroacoustics. | S01 App L, pp.236-238; 6.3.1.3 p.137 |
| Product breakdown structure | The structure of the product into elements; requirements are defined against it. An example figure is in the handbook. | S01 4.2 text; App G Figure G.3-1 |
| Verification matrix (hardware rows) | Same table as the SE (method, facility, phase, results). | S01 Table D-1, p.202 |
| Technical resource budgets and margins | Mass margin and power margin are required technical performance measures. Performance margins are a listed tool for assessing change impact. | S01 App J 7.4 p.231; 6.2 requirements changes, Performance Margins tool p.133; S04 p.169 |
| Design analyses at review | Preliminary then detailed analyses of mechanical loads, stress, fracture control and torque margins; thermal environment analyses; limited-life items; material properties tests (CDR). | S05 PDR and CDR criteria (PDR-8 on margins); S02 Table G-7 criterion 13 |
| Technical data package at CDR | Integrated schematics, spares provisioning list, interface control documents, engineering analyses, specifications, defined operational limits and constraints, updated resource utilization and margins. | S02 Table G-7 entrance 6.a to 6.f |
| PDR package for hardware | Subsystem design specifications with trade-offs, status of margins and TPMs, preliminary drawing tree, ICDs ready to baseline, updated resource estimates. | S02 Table G-6 entrance 6 |
| Design FMEA | Standard exists and covers design FMEA, supplemental FMEA-MSR and process FMEA. The seven steps (plan, structure analysis, function analysis, failure analysis, risk analysis, optimization, results documentation) come from a third-party guide only. | S25 scope; S29 (secondary) |
| Bill of materials | No source opened. See section 8. | none |
| Engineering design report structure | No source found that defines a typical structure. See section 8. | none |

### 4.2 Mapping: source document section to Final Report section

| Source document section | Proposed Final Report section | Model content that can fill it | Fill |
|---|---|---|---|
| S01 4.2 and App G Fig G.3-1 (product breakdown); S06 Tables 20, 21 (system structure from composition) | Parts and attributes with values | Part tree (composition), attributes with values and units. | Model |
| S06 Table 10 (mass roll-up) and S01 App L 3.2.1 (mass of the element) | Parts and attributes with values | Mass attribute if modeled. Otherwise listed as missing. | Partial |
| S01 App L 3.1.1 interface description; 3.2.2 to 3.2.6 by type | Interface table (part.port to part.port, what crosses, unconnected ports) | Connections, ports, item flows with kind and unit (S06 Table 28). Unconnected ports. | Model |
| S01 App L 3.1.2 responsibilities; 3.1.3 coordinate systems; 3.1.4 units and tolerances | Physical data the model lacks | Units appear only as typed values. Coordinate systems, tolerances and responsibilities are not in a model. | Gap |
| S01 App L 3.2.3, 3.2.7 (fluid, environments, loads, vibroacoustics, EMC) | Physical data the model lacks | Not in a model unless the author modeled attributes for them. | Gap |
| S01 Table D-1 (requirements, method, results) | Requirements on each part with satisfied and verified status | Requirements satisfied by the part, verify links per requirement, status flags. Facility, phase and results are not in a model. | Partial |
| S01 App J 7.4 and S04 p.169 (mass margin, power margin) | Parameters, constraints and equations | Constraints and equations in the model, parameters with values, and a computed check if the constraint can be evaluated. Margin policy and allowance are not in a model. | Partial |
| S06 Tables 8 to 10 (parameter owned by a constraint block; mass roll-up) | Parameters, constraints and equations | Constraint definitions, bound attributes, roll-up equations. | Model |
| S05 PDR and CDR: loads, stress, fracture control, torque margins, thermal analyses; S02 G-7 criterion 13 material tests | Physical data the model lacks | Not in a model. List as expected at review. | Gap |
| S02 Table G-7 entrance 6.e (defined operational limits and constraints) | Modes and triggers that affect hardware | States, transitions, triggers, actions, and constraints that carry limits if present. | Partial |
| S29 DFMEA steps 2 and 3 (structure analysis, function analysis) | Parts and attributes; modes and triggers | The parts list and the actions allocated to parts can seed a structure and function list. Failure modes, effects, causes and ratings are not in a model. Do not present as a DFMEA. | Partial |
| S02 Table G-6 and G-7 (technical data package items) | Not in the model, gaps | Schematics, spares list, drawings, build-to specifications are not in a model. | Gap |

### 4.3 What the ME does not need or finds overwhelming

| Statement | Source | Strength |
|---|---|---|
| Models are often too abstract or complex for non-experts, and views are geared to engineers. Interviewees want audience-specific, low-threshold views. CAD-integrated views were proposed as a pathway. | S17 Sections 4.1, 4.3.2, 4.3.4 | Interviews, n=8, German industry, no non-technical stakeholders interviewed (S17 5.4) |
| A graphic can be read through the domain or the notation, and the two interfere. | S23 abstract | Abstract only |
| A claim that mechanical engineers struggle more than other groups with modeling languages appeared only in a search snippet of a secondary text. The paper itself shows only a general abstract. | S24 abstract | Not verified for ME. Do not cite. |
| No source says which model content an ME can skip. The proposed "Leave out" (behavior detail, package organization, validation mechanics) is a design judgment. | none found | Gap |

## 5. Project manager

### 5.1 Documents the role produces or relies on

| Document | Typical sections or fields (from source) | Source |
|---|---|---|
| Project plan | Overview (introduction, objectives, mission description and technical approach, governance, stakeholder definition); baselines (requirements, WBS, schedule, resources, joint cost and schedule confidence level); control plans (technical, schedule and cost control, with leading indicators). | S03 App H.3, pp.116-121 |
| Leading indicator set | Required: technical performance measures (mass and power margin), review trends. Recommended: requirement trends, interface trends (percent ICD approval, TBD and TBR burn-down), verification trends (closure burn-down, waivers), software, problem reports, cost, schedule, staffing, manufacturing. | S03 App H p.120; S04 p.169 |
| Technical status report and assessment | Status reporting against technical measures; assessment turns status into trends. Practice: use a consistent format at all levels, roll up by WBS or PBS, summarize condition with color-coded alert zones. Monthly tracking is typical. | S01 6.7.1.2, pp.158-159 |
| Status meetings | Monthly status reviews, control board meetings, weekly status reports. | S04 meetings table (page not recorded) |
| Risk register | Category, risk statement, likelihood, consequence, mitigation, owner, WBS or schedule link, expected closure, changes. Sample columns include status, target rating, plan status. | S08 2.3.4, pp.21-23, Table 2-4 |
| Requirements traceability matrix | The SE maintains it; the PM keeps leadership informed of cost, schedule and performance effects of requirement changes. | S07 p.111 |
| Technical performance measures | Collected over time to show trends and forecast progress. Used as evidence for entrance and exit criteria. Fifteen core categories. | S07 p.105, Table 4-2 |
| Review readiness | PDR entrance products and success criteria (cost, schedule, risk, margins, interfaces, TBD and TBR, trade studies). The PM approves and funds the review plan and trade-off analyses. | S02 Tables G-6, G-7; S07 3.4 pp.67-71 |
| Project management plan and SEMP | The PMP is the master plan; the SEMP covers the technical elements and must stay consistent. The SE supplies basis of estimates and technical risk input. | S09 Relationships article |
| PMBOK artifacts (traceability matrix, risk register, work performance report, stakeholder register) | Not confirmed. The public PMI text says only that a "Models, Methods, and Artifacts" section exists. | S26 (abstract) |

### 5.2 Mapping: source document section to Final Report section

| Source document section | Proposed Final Report section | Model content that can fill it | Fill |
|---|---|---|---|
| S03 App H 1.3 (systems to be developed, system interfaces) and 2.2 (WBS baseline) | Scope at a glance (top-level breakdown, counts) | Top-level part tree and counts of parts, ports, requirements. The architecture is not the WBS (S06 p.17). Label it as the model's structure. | Partial |
| S03 App H 1.2, 1.4, 1.5, 2.3 to 2.5 (objectives, governance, schedule, resources, confidence level) | Not in the model, gaps | Not in a model unless modeled. | Gap |
| S01 6.7.1.2 (roll up by PBS, consistent format, status condition) | Requirements scorecard (satisfied, verified, both, neither) | Counts by link status, grouped by top-level part. | Model |
| S01 6.7.1.2 (color-coded alert zones) | Requirements scorecard | Thresholds come from the project. A model has none. Show counts, and show a color only for a rule the report states itself. | Partial |
| S03 App H and S04 p.169: requirement trends | Requirements scorecard | Snapshot counts only. Percent growth and change counts need two model versions. | Partial |
| S03 App H and S04 p.169: interface trends (percent ICD approval, TBD and TBR burn-down) | Subsystem dependencies; ranked gaps | Share of ports connected and typed, as a proxy. ICD approval status is not in a model. | Partial |
| S03 App H and S04 p.169: verification trends (closure burn-down, waivers) | Requirements scorecard | Verified count now. Burn-down needs versions. Waivers are not in a model. | Partial |
| S01 App J 7.4; S04 p.169: mass and power margin | Scope at a glance or gaps | Only if mass and power attributes and a constraint exist. Otherwise a stated gap. | Partial |
| S03 App H and S04 p.169: cost, schedule, staffing, problem reports, manufacturing trends | Not in the model, gaps | None. Never invent dates, costs or percentages. | Gap |
| S08 2.3.4: risk statement, WBS link | Ranked gaps with why each matters and which discipline owns it | A gap statement ("requirement R has no verify link") and its part (the WBS-like link). | Partial |
| S08 2.3.4: likelihood, consequence, owner, closure date, mitigation | Ranked gaps | Not in a model. Do not assign likelihood or consequence. Ranking must follow a stated rule (for example unverified requirements first). Call the list model gaps, not risks. | Gap |
| S07 3.4 pp.67-71: allocated baseline complete when requirements are allocated to the lowest level, interfaces documented, verification requirements documented | Decisions needed before the next review | Unallocated requirements, undocumented interfaces, requirements without verification. | Model |
| S07 3.4 PM responsibilities (approve trade-offs, plan to CDR) | Decisions needed before the next review | Phrase as questions for the SE. Trade studies are not in a model. | Gap |
| S02 Table G-6 entrance and success criteria | How far to trust this report | Pillar validation result and fact-check score from the tool itself, plus the list of criteria the model cannot show. | Partial |
| S09 Relationships article: communication between PM and SE; basis of estimates | Questions to take to the systems engineer | Question list is generated from the gaps. | Partial |
| S07 p.105: TPM as evidence for review criteria | Scope at a glance or gaps | Only TPM-like values stated in the model. | Partial |

### 5.3 What the PM does not need or finds overwhelming

| Statement | Source | Strength |
|---|---|---|
| Stakeholders outside engineering are largely excluded from model use. Marketing and sales staff were named as excluded. Stakeholders often prefer Excel or PowerPoint to modeling tools. | S17 Sections 4.1, 4.1.4, 4.2.2 | Interviews, n=8 |
| Benefit studies treat "common understanding" and "more stakeholder involvement" as categories to measure. Outcome metrics include assessments from technical reviews. | S20 pp.14-17 | Framework paper |
| Two thirds of claimed MBSE benefits rest on perceived evidence only. This is a reason to measure comprehension rather than assume it. | S21 abstract | Abstract only |
| No source says which model details a PM can skip. The proposal to omit signal-level and equation detail is a design judgment. | none found | Gap |

## 6. Shared skeleton and explanation design

| Skeleton element in WP3 | Evidence | Source |
|---|---|---|
| Header: audience, trust line | Stakeholder and concern identification in a description. Goodness checklist asks whether the explanation shows accuracy, reliability and trustworthiness. | S12 clause 6; S16 App A |
| Bottom line, three sentences at most | Explanations are selected: people expect one or two causes, not a full cause list. No source sets a sentence count, so the limit is a design choice. | S15 1.2 p.6 |
| "Why it matters" narrative | Explanations are causal and contrastive (why this instead of that). Probabilities are less effective than causes. | S15 1.2 p.6 |
| Questions to take to the SE | Explanation is social: a transfer of knowledge shaped by what the explainer believes the reader knows. | S15 1.2 p.6 |
| Not in the model section | The goodness checklist includes sufficient detail and completeness, so stating what is missing supports it. | S16 App A |
| SE expert rubric for RQ1 (correct, complete, relevant, nothing invented) | The seven goodness items (helps me understand, satisfying, sufficiently detailed, complete, actionable, accurate or reliable, trustworthy) can be reused as a second rubric. The satisfaction scale is validated for the user's side (WP6). | S16 App A, Table 3, App C |
| Glossary of terms used | Ground for "gloss each term once": notation and domain readings interfere for novices. | S23 abstract |

## 7. Role section list: confirm, change, add

| Role | Proposed section (WP3) | Evidence verdict | Suggested change |
|---|---|---|---|
| ME | Parts and attributes with values | Confirmed (S01 PBS, S06 Tables 20 to 21) | None |
| ME | Interface table | Confirmed (S01 App L, S06 Table 28) | Add the by-type labels (mechanical, fluid, power, signal) when the model types the flow |
| ME | Requirements on each part with satisfied and verified status | Confirmed (S01 Table D-1) | None |
| ME | Parameters, constraints and equations | Confirmed (S01 App J 7.4, S06 Tables 8 to 10) | Add a "margin check" line only when the model states a limit |
| ME | Modes and triggers that affect hardware | Weak evidence (S02 G-7 6.e on operational limits) | Keep, but short |
| ME | Physical data the model lacks | Confirmed and extended (S01 App L, S05, S02 G-7) | Use these headings: mass properties, coordinate systems, units and tolerances, loads, stress and thermal analyses, environments, materials |
| PM | Scope at a glance | Partial (S03 App H) | State that the model structure is not the WBS |
| PM | Requirements scorecard | Confirmed (S01 6.7.1.2, S03, S04) | Add interface and TBD counts. Snapshot only, no trends |
| PM | Ranked gaps | Changed (S08) | Rename "model gaps"; no likelihood or consequence; state the ranking rule |
| PM | Subsystem dependencies | Weak direct evidence (S03 interface trends) | Keep as a derived view |
| PM | Decisions needed before the next review | Confirmed (S07 3.4, S02) | Use allocated baseline completeness as the test |
| PM | How far to trust this report | Confirmed (S16 trust items) | None |
| SE | Full traceability matrix with orphans | Confirmed (S01 Table D-1, S07 p.111) | Add verification method column, marked "from model" or "not stated" |
| SE | Interface inventory and port checks | Confirmed (S06 Table 29) | None |
| SE | Behavior | Confirmed as a view (S10), weak as a review document | Keep |
| SE | Cross-view consistency findings | Confirmed (S12 clause 6.9, S06 Tables 19, 22) | None |
| SE | Package organization | Confirmed as a view only (S10 browser view) | Keep short |
| SE | Model-quality checklist | Confirmed (S06 validation questions, S28 precedent) | Use the S06 questions as the starting list |
| SE | Recommended model edits | Not a source-backed document type | Keep as the tool's own contribution |

## 8. Gaps: no good source found

| Gap | What was looked for | Result |
|---|---|---|
| Per-role "does not need" or "finds overwhelming" | Studies of ME or PM comprehension of SysML models | Only general non-modeler findings (S17, S23). Nothing role-specific that was opened. |
| Mechanical engineer reading SysML | Study of mechanical engineers using system models | One claim in a snippet (S24) not confirmed. |
| Bill of materials | A standard or handbook section defining BOM content | None opened. |
| Engineering design report structure | A published outline for a mechanical design report | None found. NASA review criteria (S02, S05) were used instead. |
| Technical budgets beyond mass and power | Thermal and other budget formats | Only mass and power margins confirmed (S01, S04). |
| N2 diagram | Guidance in the NASA handbook | Appendix F removed (S01 p.205). |
| Requirements compliance matrix (hardware) | Hardware-level compliance matrix | The NASA compliance matrix is about compliance with NPR requirements (S01 3.11, App J 9.0), a different thing. The verification matrix (Table D-1) is the closest. |
| PM artifact list from PMBOK | Names and fields of the registers and reports | Not confirmed (S26). |
| PM view of MBSE value | PM-specific studies | One vendor-heavy result set only. Not used. |
| Generated-summary length | Evidence for a 3-sentence bottom line | None. Design choice. |
| Role-specific viewpoints in SysML v2 | A standard set of stakeholder viewpoints | None defined (S10). |
| Verification of model content against MagicGrid cells | Official cell definitions | Book not opened. |
| Evidence on whether role-shaped reports improve comprehension | A direct study | None found. S21 shows MBSE value claims are mostly perceived, not measured. This is the pilot's question. |

## 9. Not verified

These were in the seed list or turned up in searches. They are not cited above as support.

| Item | What was sought | Why it is not verified |
|---|---|---|
| ISO/IEC/IEEE 15289 | Content of life-cycle information items | ISO pages returned 403 and no preview opened. Only catalog descriptions appeared in search results. |
| INCOSE Systems Engineering Handbook v5 | Technical process outputs, information items, input and output appendix | Publisher pages blocked or paywalled. An unauthorized full copy surfaced and was not used. |
| PMBOK artifacts | Requirements traceability matrix, risk register, work performance report, stakeholder register | Public PMI text lists no artifacts (S26). |
| AIAG-VDA FMEA Handbook and SAE J1739 body | Design FMEA required inputs and contents | Only the SAE scope (S25) and a third-party summary (S29). Publisher news page returned 404. |
| NASA Expanded Guidance for Systems Engineering | N2 diagrams, MOE, MOP and TPM detail | Referenced in S01 but hosted on a site not opened. |
| NPR 7120.5 current status | Whether 7120.5F was extended or replaced after 2026-08-03 | Cover shows expiry. A 2024 interim directive appeared in a search result and was not opened. |
| MagicGrid Book of Knowledge | Official grid cells | Book not opened. |
| SERC-2020-SR-001 findings | Benefits and obstacles by role | PDF not retrievable; only metadata (S22). |
| SAIC rule list | Which checks exist | Rule list not opened (S28). |
| DoD SEP Outline 4.1 | SEP section list | Downloaded, not read, not used. |
| SysML v2 language specification text | Normative view and viewpoint clauses | PDF not opened. The library files (S10) were used. |
| Cameo report templates | Template contents | No public source found. Only the Collaborator datasheet (S27). |
| Albers and Zingel full text | Mechanical engineer findings | Paywalled. |
| Springer paper on 2D SysML diagrams and mental models | Abstraction gap statements | Login redirect; not opened. |

## 10. Notes for WP3

- The tool reads one model at a time. Trend indicators from S03 and S04 (requirement growth, ICD approval, burn-down)
  need the change-impact feature (R3). Until then the PM report shows counts only.
- Where a model has no data (verification method, owner, margin limit, coordinate system), the report should name the
  field as missing, using the field names in this file, so the SE knows what to add.
- The persona "Decisions this reader makes" can be written from section 3.1, 4.1 and 5.1 above. The "Gaps to surface"
  lists can be taken from the Gap rows of sections 3.2, 4.2 and 5.2.
- Move to the persona file only what steers the explanation. Background on each role stays here.

## 11. Role background (moved from the persona files)

Moved verbatim from `sysml_agents/personas/*.md` on 2026-11-15 (WP3), when the persona bodies were replaced by explanation guidance.
This is background written for the project, not evidence: it cites no source and is not used as support anywhere in this file.

### 11.1 Mechanical Engineer (ME)

**Role Overview.** The Mechanical Engineer designs, analyzes, prototypes, and tests physical hardware, mechanisms, thermal systems, and
structural components from concept through mass manufacturing or deployment.

**Core Responsibilities**
* Create 3D CAD models, 2D technical drawings, and Geometric Dimensioning and Tolerancing (GD&T).
* Perform structural, thermal, or fluid simulations using Finite Element Analysis (FEA) and Computational Fluid Dynamics (CFD).
* Select materials, manufacturing processes (machining, injection molding, sheet metal), and vendor components.
* Support assembly, physical testing, and root-cause analysis on hardware prototypes.

**Key Skills**
* **CAD & Simulation:** Proficiency in parametric modeling and stress/thermal simulation.
* **Design for Manufacturing & Assembly (DFMA):** Optimize parts for cost, yield, and assembly ease.
* **Hands-on Prototyping & Testing:** Build, instrument, and test physical hardware testbeds.
* **Cross-Disciplinary Coordination:** Align mechanical constraints with electrical packaging and systems requirements.

**Tools & Frameworks**
* CAD Software (SolidWorks, Creo, NX, Fusion 360).
* FEA/CFD Tools (ANSYS, SolidWorks Simulation, Simcenter).
* PDM/PLM Systems (Teamcenter, Windchill).

The old "How to explain to this person" bullets were kept in substance in the new `mechanical.md` (lead with parts and boundaries, tie
limits to parts, say what the model does not give instead of assuming typical values, never assume a particular tool). Its last bullet
("explain SysML terms only when the reader's level calls for it") was dropped with the experience levels.

### 11.2 Project Manager (PM)

**Role Overview.** The Project Manager drives the end-to-end delivery of projects, balancing constraints of scope, schedule, cost, and
quality while acting as the primary communication bridge between executive sponsors, technical teams, and external stakeholders.

**Core Responsibilities**
* Define project charters, work breakdown structures (WBS), and master schedules.
* Manage resource allocation, budget tracking, and variance analysis.
* Facilitate risk identification, mitigation strategies, and issue escalation.
* Translate business objectives into actionable team milestones.

**Key Skills**
* **Leadership & Influence:** Guide cross-functional teams without direct line-authority.
* **Stakeholder Management:** Conduct stakeholder mapping, analysis, and expectation management.
* **Communication:** Translate complex technical status updates into executive business language.
* **Financial & Scope Control:** Monitor burn rates, change requests, and contract deliverables.

**Tools & Frameworks**
* Project management software (Jira, Asana, MS Project, Smartsheet).
* Methodologies: Agile/Scrum, Waterfall, Hybrid, Critical Path Method (CPM).

### 11.3 Systems Engineer (SE)

**Role Overview.** The Systems Engineer designs, integrates, and manages complex multi-disciplinary systems over their life cycle. They
ensure that mechanical, electrical, software, and human elements work together to meet system requirements and operational goals.

**Core Responsibilities**
* Capture, baseline, and trace functional and non-functional requirements (SysML/INCOSE framework).
* Perform trade studies, interface control management, and system architecture design.
* Lead verification and validation (V&V), test planning, and failure mode analysis (FMEA/FMECA).
* Serve as the technical bridge between specialized engineering sub-teams and the Project Manager.

**Key Skills**
* **Systems Thinking:** Understand emergent behavior across interacting hardware and software sub-systems.
* **Requirements Management:** Decompose high-level customer needs into verifiable technical specifications.
* **Interface & Configuration Control:** Manage strict boundary definitions between mechanical, electrical, and software teams.
* **Risk & Hazard Analysis:** Identify system-level vulnerabilities and mitigation paths.

**Tools & Frameworks**
* Model-Based Systems Engineering (MBSE) tools (Cameo, Enterprise Architect, MagicDraw).
* Requirements tools (DOORS, Jama Connect).
* Standards: INCOSE guidelines, ISO/IEC/IEEE 15288.

## 12. Sources for the version 2 report structure

Added 2026-11-16 for the version 2 Final Report (plain-language summary with figures, one template per role; contract in
[REPORT_SPEC.md](REPORT_SPEC.md)). The three pages were named by the researcher and opened in full for this work.

| ID | Source | Link | Confidence | What was taken from it |
|---|---|---|---|---|
| S30 | OMG, "SysML v1" page (nine diagram types). | https://www.omg.org/sysml/sysmlv1/ | opened and read | The nine diagram types in four groups: structure (block definition, internal block, package), behavior (use case, activity, sequence, state machine), requirement (with satisfy and verify links to the elements that meet or test a requirement) and parametric (constraints on property values, linking design to analysis). The report's eight figure kinds map onto these; the sequence diagram is the one type the milk frother model has no content for. |
| S31 | Samares Engineering, "From MBSE models to generated documents" (article). | https://www.samares-engineering.com/en/articles/mbse-models-to-generated-documents | opened and read | Fix each chapter's content and format (list, table, image) early, using example output: the reason for hand-rendered sample reports before any code. Keep static content in the template and pull dynamic content from the model; information the model does not hold is completed outside it: the reason for the static, template and model-note provenance and for "the model does not state". Include only what the reader needs. Generated documents serve readers who cannot read modeling notation: the reason for plain names and short figure captions. Its example specification has a context chapter (external actors and a diagram), an interfaces chapter (source, target, flow) and a components chapter (each with its functions and requirements): the reason the mechanical engineer report reads structure, then requirements by part. It also advises reviewing generated output and building reusable, parameterized templates. |
| S32 | SysML.org, "SysML example tutorial" (Griffin Space Vehicle example). | https://sysml.org/tutorials/sysml-example-tutorial/ | opened and read | The order in which an example model is presented view by view: architecture (package diagrams and allocation tables), then requirements (requirement and use case diagrams), then system analysis (activity diagrams), then system design (block definition, sequence and state machine diagrams), then implementation and test (package diagrams only). The page shows no internal block or parametric diagrams. This order supports keeping the researcher's outline order for the systems engineer report. |
