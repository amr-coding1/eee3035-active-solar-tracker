# EEE3035 Engineering Professional Studies — module research for Group 8 (Active Solar Tracker)

Compiled 30 Nov 2026 from public web sources only. Every factual claim carries a URL. Items marked **[UNVERIFIED]** or **[INFERENCE]** are not confirmed by a public Surrey source and should be checked against SurreyLearn / the module handbook / Dr Stolojan's brief, which always take precedence.

---

## Executive summary (most mark-relevant first)

1. **The public 2026/7 module descriptor tells you what the 65% report is marked on.** Group part: state of the art / technical landscape, economic benefit, systems-engineering approach, SDG alignment. Individual part: design, implementation and results for your own sub-system, findings against objectives, and group + individual reflection. It also explicitly expects a **risk matrix compared with the one in the original brief** and a **financial plan with costings**. Build the contents page around exactly these nouns. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
2. **Six learning outcomes are mapped to AHEP4 codes**: LO1 → C6, C13; LO2 → C5, C7, C11; LO3 → C9, C10, C14; LO4 → C8; LO5 → C16, C17; LO6 → C2, C18 (+ "E2"). A one-page "where each outcome is evidenced" table in the report makes the marker's job trivial. (same URL)
3. **Risk and project management was your weakest area (11/20) and is a whole learning outcome (LO3)**, which also covers *security* risk and *quality / continuous improvement* — two things groups usually omit. Show a before/after risk register, a security-risk row set (ThingSpeak keys, Wi-Fi, data), and a PDCA loop. (same URL; AHEP wording https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)
4. **AI use is itself assessed** (LO6: critical, transparent evaluation of AI use and AI-generated content) and **undeclared AI help is misconduct** under Surrey's 2026/27 regulations B2. A verbatim log with verification and rejection notes is both a mark-earner and your protection. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035 ; https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf)
5. **Keep pre-AI drafts.** Surrey's originality declaration means you agree to hand over draft material you wrote before any presentational improvement, and work may be run through Turnitin Authorship Investigate. (B2 regs, URL above)
6. **First-class descriptors elsewhere in the UK converge on the same things**: demanding objectives fully achieved, justified decisions with alternatives, evaluation tied to self-defined success criteria, limitations fully discussed, and objective critical reflection. Your net-energy-gain result with an uncertainty statement is the centrepiece. (https://sussex.ac.uk/ei/internal/forstudents/informatics/undergraduate/finalyearprojects/reportmarkingcriteria ; https://york.ac.uk/media/computer-science/documents/PRCP%20Marking%20Criteria.pdf)
7. **Presentation (25%) is split**: group marks for structure, visual/audio aids and links between speakers; individual marks for voice, audibility, pace and timing. Rehearse handovers and timing, not just content. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
8. **Demos go wrong — have a plan B** (recorded video, logged data, a simpler demo). A January indoor demo of a sun tracker needs an artificial "sun" and pre-recorded outdoor data. (https://teaching.dcs.aber.ac.uk/docs/2022/MMP/information/demonstrations/preparation.html ; https://www.cs.columbia.edu/~hgs/etc/demo-hints.html)
9. **Peer marking moves the group component.** Surrey's formula is not public; in the widely used WebPA model a weak rating can move a mark by tens of points, and not submitting your own ratings is penalised. Keep dated evidence of contribution. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035 ; https://webpaproject.lboro.ac.uk/WorkedExample)
10. **Could not be verified publicly**: the actual marking rubric/weightings inside the 65% and 25%, Surrey's student-facing AI "levels" and referencing format (behind SurreyLearn login), and the peer-marking algorithm. Get these from SurreyLearn before finalising.

---

## 1. EEE3035 module descriptor (public catalogue)

### 1.1 Sources and years

| Year | URL | Module leader | Notes |
|---|---|---|---|
| 2026/7 (current) | https://catalogue.surrey.ac.uk/2026-7/module/EEE3035 | Vlad Stolojan | Fetched and read in full |
| 2023/4 | https://catalogue.surrey.ac.uk/2023-4/module/EEE3035 | David Carey | Fetched for comparison |
| 2019/0 – 2027/8 | e.g. https://catalogue.surrey.ac.uk/2025-6/module/EEE3035 , https://catalogue.surrey.ac.uk/2027-8/module/EEE3035 | — | Exist in the catalogue; **not read** for this report |

### 1.2 Basic facts (2026/7)

- 15 credits, FHEQ Level 6, Semester 1, compulsory on the EE / EEE / Astronautics / Computer & Internet Engineering BEng and MEng programmes. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- Workload split: 98 h independent, 21 h lab, 6 h lectures, 5 h seminars, 10 h guided learning, 10 h captured content. (same)
- Aims: hands-on team product design, implementation and presentation; understanding of design process and professional practice including project management, leadership, sustainability and the SDGs, security, ethics, EDI and responsible AI use. (same)
- The programme is IET-accredited on behalf of the Engineering Council (BEng: full IEng, partial CEng; MEng: full CEng academic requirement), which is why AHEP codes are attached to the outcomes. (https://www.surrey.ac.uk/undergraduate/electronic-engineering/2027)

### 1.3 Learning outcomes and AHEP4 mapping (2026/7, paraphrased)

| LO | What you must show | AHEP refs given |
|---|---|---|
| 001 | Choose and apply materials, equipment, technologies and processes, knowing their limits; systems approach to complex problems | C6, C13 |
| 002 | Design and evaluate innovative solutions for user/societal/business/customer needs, incl. H&S, diversity, environmental impact, codes and standards | C5, C7, C11 |
| 003 | Apply project and risk management (incl. security risk), quality systems and continuous improvement | C9, C10, C14 |
| 004 | Identify and analyse ethical concerns; reasoned choices using professional codes | C8 |
| 005 | Contribute as individual and team member; communicate in writing and orally | C16, C17 |
| 006 | Set and reflect on personal goals in writing (CPD); critically and transparently evaluate AI use and AI-generated content | C2, C18, "E2" |

Source: https://catalogue.surrey.ac.uk/2026-7/module/EEE3035

Notes and flags:
- **"E2" is not an AHEP4 bachelor's/MEng code** in the Engineering Council table (which uses B, C, M prefixes). **[UNVERIFIED]** what it refers to — possibly an internal Surrey attribute. (table: https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)
- **Change since 2023/4:** the older descriptor mapped LO1 to C4, C6, C13; LO2 to C5, C7, C12, C14; LO3 to C9, C10, C15; LO4 to C8, C11; LO6 to C18 only. The AI clause in LO6 is new. (https://catalogue.surrey.ac.uk/2023-4/module/EEE3035)
- C15 (engineering and project management) is no longer a listed reference in 2026/7 even though LO3's wording still says project management. **[INFERENCE]** evidence C15-type content anyway; it costs nothing and the marker asked for it.

### 1.4 Assessment pattern

| Unit | 2026/7 | 2023/4 |
|---|---|---|
| Outline Design Brief | 10% | 16% |
| Final Project Report | 65% | 50% |
| Project Presentation (+ demo) | 25% | 34% |

Sources: https://catalogue.surrey.ac.uk/2026-7/module/EEE3035 ; https://catalogue.surrey.ac.uk/2023-4/module/EEE3035

The report has gained weight and shrunk: 20–25 pages now versus 35–40 pages in 2023/4. Concision is being rewarded; old exemplars from earlier cohorts will be too long to copy in structure. (same two URLs)

### 1.5 Assessment strategy (2026/7)

- **Design brief** (done): product and innovation beyond existing options; technical approach; sustainability/SDGs; project management with a diagrammatic work plan, risk analysis, costs. Appendices: SAGE-HDR ethics self-assessment, equality impact assessment, data management plan, weekly group outcomes summary. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- **Final report, 20–25 pages excluding appendices**, assessing group and individual work:
  - Group: state of the art and technical landscape; economic benefit; systems engineering approach; SDG alignment.
  - Individual: design, technical implementation and results for own parts; summary of findings against objectives; group and individual reflections.
  - Also: risk assessment matrix **compared with the original brief**, and a financial plan with costings. (same)
- **Presentation and demonstration**: assesses the finished product, technical achievement and presentation skills. Group judged on structure, visual and audio aids, links between speakers; individuals on voice, audibility, pace, timing. (same)
- **Peer marking** of group members influences the group component. (same)
- Indicative timing in the catalogue is report end of Week 11 and presentation start of Week 15; it says to confirm against the departmental calendar. (same)
- Alternative (resit-type) assessment: 3,000-word essay on group work in engineering. (same)

### 1.6 Indicative content — the "lecture tools" to use visibly

Systems engineering and design analysis; prioritisation strategies and risk analysis; sustainability, SDGs, circular economy; leadership styles; EDI and unconscious bias; TRLs, hype cycles, disruptive technology; ISO 9000/9001 and PDCA; Industry 4.0/5.0, additive manufacturing, horizontal vs vertical integration; Lean and Six Sigma; group presentation skills. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)

**[INFERENCE]** The module leader's "use lecture tools visibly" maps onto this list. Cheap, visible uses for Group 8: a TRL claim for the prototype (start vs end), a PDCA cycle on the tracking algorithm, a circular-economy end-of-life table, a named leadership style in the reflection, MoSCoW as the prioritisation strategy.

The descriptor also says teaching aims at independent design and V&V skills and at leadership within a client relationship, including seeking client clarification on progress — so log the questions you asked the module leader/supervisor and what changed. (same URL)

### 1.7 Marking criteria

**[UNVERIFIED]** No public marking rubric, criterion weightings, or the 50/50 individual/group split appear in the catalogue. The 50/50 split, "initials on every heading", mandatory appendices and the 11 Dec deadline come from your module brief, not from a public page.

---

## 2. Generative AI: Surrey rules and UK good practice

### 2.1 What Surrey says publicly

- **Module level:** AI language models are a stated teaching method on EEE3035 (understanding challenges, idea generation), and LO6 assesses critical and transparent evaluation of AI use and AI output. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- **University level:** from September 2026 each module carries guidance on when AI may be used and where it is restricted; My AI Surrey is the managed platform for approved tools. (https://my.surrey.ac.uk/using-ai-surrey)
- Surrey's AI in Education Framework says assessment is being redesigned to mark reasoning and understanding; a correct AI-produced answer alone will not earn a good grade. (https://my.surrey.ac.uk/node/12685)
- Students are told to check the assessment brief or ask the module leader what level of AI use is allowed for each assessment. (https://help.surrey.ac.uk/article/where-can-i-find-help-and-advice-about-using-artificial-intelligence-responsibly-my-work)
- **[UNVERIFIED]** The detailed student guidance ("The use of Gen AI in your studies", "Using AI responsibly and ethically", FAQs) sits on SurreyLearn behind login; links are listed at https://my.surrey.ac.uk/node/12685 but could not be read. No public Surrey Library page on *how to format* an AI reference was found. The claim that the module recommends Copilot/myAI comes from your module leader, not a public page.

### 2.2 Misconduct rules (Regulations B2, 2026/27)

Source for all bullets: https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf

- Plagiarism expressly covers material taken from generative AI (reg 18), and passing off AI-generated text, images, music or code as original (reg 19(vi)).
- Not declaring AI help with presentation (language, syntax, spelling, layout) is misconduct, as is failing to supply the draft you gave the tool (reg 20(i)).
- The Declaration of Originality requires acknowledging any AI-generated content, with references where relevant (reg 14).
- By submitting you accept Turnitin Authorship Investigate checks and agree to provide, on request, drafts you completed before presentational improvement (reg 14).
- Suspected unauthorised AI use normally goes to a formal discussion with an Academic Integrity Officer (Appendix 1; regs 32–48).
- Penalty table: a first standard or serious offence generally means zero for the unit of assessment; third or severe cases normally mean termination of registration (Table 1).
- **Group work:** a panel decides whether misconduct applies to all or only some members, based on the brief and individual contributions (reg 69). This is the hard reason for initials on every heading and a per-person AI log.

Plain-language summary of the same points: https://help.surrey.ac.uk/article/what-academic-misconduct (intent does not determine whether an offence occurred).

Data handling: Surrey's Generative AI Procedure (v1.0, effective 18 Dec 2025) is staff-scoped, but its rules are the safe default — check tools against the approved list and do not put personal, restricted or confidential data into public AI tools. (https://www.surrey.ac.uk/sites/default/files/2025-12/generative-ai-procedure.pdf)

### 2.3 How to reference AI (no public Surrey format found — use these, then confirm)

- **IEEE** has issued no guidance; York's library advises treating output as a private communication cited in text only, not in the reference list. (https://subjectguides.york.ac.uk/referencing-style-guides/generative-ai)
- **Harvard-type**: company, year, tool name and version, a "[Generative AI]" label, URL and access date (York); or a personal-communication form (Loughborough, UCL). (https://subjectguides.york.ac.uk/referencing-style-guides/generative-ai ; https://lboro.ac.uk/students/handbook/assessments/coursework-feedback/generative-ai/referencing-gen-ai/ ; https://library-guides.ucl.ac.uk/harvard/generative-ai)
- **Acknowledge vs cite:** UCL's default is to declare tool use in an acknowledgements section and not list the AI as an author or source; citing is for cases where AI output is itself used as a source. (https://library-guides.ucl.ac.uk/harvard/generative-ai)
- York notes full prompts/outputs may go in an appendix so readers can see exactly what was generated. (https://subjectguides.york.ac.uk/referencing-style-guides/generative-ai)

### 2.4 What a strong AI usage log contains (synthesis of UK/peer guidance)

| Field | Why | Source |
|---|---|---|
| Entry ID, date, author initials | Ties each use to a person and a report section | Loughborough: keep records and version history — https://lboro.ac.uk/students/handbook/assessments/coursework-feedback/generative-ai/referencing-gen-ai/ |
| Tool, version, URL/account (e.g. Copilot via Surrey login) | Standard elements of any AI acknowledgement | https://subjectguides.york.ac.uk/referencing-style-guides/generative-ai ; https://www.cshss.cam.ac.uk/education/generative-artificial-intelligence-ai-and-scholarship/template-declaration-use-generative |
| Purpose / permitted-use category | Cambridge template asks which permitted use and what the tool was for | Cambridge URL above |
| **Verbatim prompt** | Birmingham, Cambridge and Loughborough templates all ask for the prompts | https://www.birmingham.ac.uk/libraries/education-excellence/gai/acknowledging-gai-by-students |
| **Raw output, pasted unedited** | Birmingham's fuller template asks for the output copied in | Birmingham URL above |
| Verification performed | King's: check facts, figures and references against reliable sources; you own the accuracy | https://www.kcl.ac.uk/about/strategy/learning-and-teaching/ai-guidance/student-guidance |
| What was kept, changed, rejected — and why | Every template asks how output was modified | Cambridge, Birmingham, Loughborough URLs above |
| Where it appears in the report (section/figure) | Monash asks where AI output sits in the work and iteration count | https://www.monash.edu/student-academic-success/ai-hub/acknowledging-the-use-of-ai |
| Reflection | LO6 assesses critical evaluation of AI use | https://catalogue.surrey.ac.uk/2026-7/module/EEE3035 |

Further record-keeping advice: keep screenshots and drafts, and annotate which parts involved AI (Monash, URL above). King's test of legitimacy is whether you can explain and defend the work without the tool (King's URL above). Being open about permitted use does not by itself lower a mark (King's URL above).

**[INFERENCE] for Group 8:** the entries that score are the ones where AI was *wrong* and you caught it (e.g. a wrong INA226 register value checked against the datasheet, an optimistic tracker-gain figure checked against PVGIS or your own data). Put a half-page AI statement and summary table in the main body, the verbatim log in an appendix, and "stronger prompts" means showing prompt iterations (role, constraints, data supplied, required output format) and why v2 beat v1.

**"AI digital twin" [INFERENCE]:** the module leader's phrase is not defined in any public source. A defensible reading is a simulation model of the tracker (PVGIS irradiance in, panel + tracker consumption model out) that AI helped build, validated against measured ThingSpeak data. Confirm the intended meaning with him.

Sector context: the Russell Group principles frame AI literacy and academic integrity as joint aims (Surrey is not a member; cited as sector practice only). (https://russellgroup.ac.uk/policy/policy-briefings/principles-use-generative-ai-tools-education)

---

## 3. AHEP4 learning outcomes and how to evidence each

Code structure verified against the Engineering Council table: 18 numbered outcomes; prefix **C** = Bachelor's (Hons) partially meeting CEng, **M** = integrated Master's, **B** = Bachelor's meeting IEng. (https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)

Correction to the codes guessed in the brief: C5 design, C7 sustainability, C9 risk, C16 teamwork, C17 communication are right; **C18 is lifelong learning**, C15 is engineering/project management, C8 ethics, C10 security, C11 EDI, C14 quality management. (same URL)

AHEP wording below is paraphrased from that table; IET commentary from https://www.theiet.org/media/10095/ahep4-the-small-print-for-heis.pdf. The "evidence" column is **[INFERENCE]** tailored to Group 8.

| Code | Topic | Requirement in brief | In EEE3035 LOs? | How Group 8 can evidence it explicitly |
|---|---|---|---|---|
| C2 | Problem analysis | Analyse complex problems to reach substantiated conclusions | LO6 | Energy balance: E_tracked − E_fixed − E_use, with first-principles and PVGIS prediction vs measurement |
| C4 | Technical literature | Select and evaluate sources for complex problems | 2023/4 only | State-of-the-art table: tracker types, published gain figures, why small-scale trackers often fail net-gain |
| C5 | Design | Solutions balancing societal, user, business, customer needs; H&S, inclusion, environment, commercial, standards | LO2 | Requirements table, MoSCoW, weighted decision matrices with rejected options, standards list |
| C6 | Systems approach | Integrated/systems approach | LO1 | Block diagram, interface table (power, I2C, Wi-Fi), V-model figure, requirement→test traceability |
| C7 | Sustainability | Evaluate environmental and societal impact and minimise adverse impact (M-level: full life cycle) | LO2 | Energy/carbon payback of the added tracker hardware, end-of-life plan, SDG 7 *targets* not just the goal |
| C8 | Ethics | Identify and analyse concerns, make reasoned choices using codes | LO4 | One real dilemma analysed against the four Statement of Ethical Principles headings; honesty about negative results |
| C9 | Risk | Use a risk management process: identify, evaluate, mitigate | LO3 | Register with L×I before/after, owners, triggers, residual; comparison with brief; realised-risk log |
| C10 | Security | Holistic, proportionate mitigation of security risks | LO3 | Threat table: API keys in firmware, Wi-Fi credentials, public ThingSpeak channel, dashboard access |
| C11 | EDI | Inclusive approach to practice | LO2 | Updated equality impact assessment; accessible dashboard (colour-blind-safe plots); inclusive team practice |
| C12 | Practical skills | Lab/workshop skills to investigate complex problems | 2023/4 only | Calibration procedure, build photos, test rig description |
| C13 | Materials, equipment, technologies, processes | Select and apply them, recognising limitations | LO1 | Component selection with stated limits (INA226 offset/resolution, servo stall and idle current, BPX65 angular response) |
| C14 | Quality management | Discuss quality management and continuous improvement | LO3 | PDCA cycle on a real iteration; firmware version control; test procedures; ISO 9001 link |
| C15 | Engineering & project management | Project and change management, commercial context, legal incl. IP | 2023/4 only | Gantt with WBS and critical path, baseline vs actual, change log, budget vs actual, IP/licences |
| C16 | Teamwork | Function as individual and as team member or leader | LO5 | Roles/RACI, minutes, action log, initials on headings, contribution matrix |
| C17 | Communication | Communicate complex matters to technical and non-technical audiences | LO5 | Report, executive summary for a lay reader, dashboard, presentation |
| C18 | Lifelong learning | Plan and record self-learning as basis for CPD | LO6 | Personal goals set at start, reviewed at end, with a dated action plan |

Points from the IET commentary worth acting on (https://www.theiet.org/media/10095/ahep4-the-small-print-for-heis.pdf):
- Ethics requires *analysis and a choice*, not a statement that issues were considered.
- Risk means a management process; lab safety inductions are not what the outcome is about. A COSHH-style safety form alone will not satisfy C9.
- Security is new in AHEP4 and requires mitigation, which presupposes identifying threats.
- EDI at C-level means *applying* an inclusive approach, not just recognising it.
- Lifelong learning is typically met through a personal development record.

MEng students in the group: the M-level versions additionally ask for original design solutions (M5), full life-cycle impact (M7), and evaluation of own and team effectiveness (M16) and of communication methods (M17). EEE3035 is mapped at C-level, but writing to the M wording is a safe way to exceed threshold. (https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)

Ethics framework to cite: the Engineering Council / RAEng Statement of Ethical Principles has four headings — professional conduct (honesty and integrity), law and public interest, knowledge and skill, leadership and communication. (https://www.engc.org.uk/professional-ethics)

---

## 4. What distinguishes a first-class group design report

### 4.1 Published UK criteria (none is Surrey's — used to infer typical expectations)

| Source | Type | What the top band requires |
|---|---|---|
| Sussex Engineering & Informatics final-year report criteria — https://sussex.ac.uk/ei/internal/forstudents/informatics/undergraduate/finalyearprojects/reportmarkingcriteria | Individual project | 70–79: all aspects understood, reasonably demanding objectives fully achieved, thorough evaluation, objective critical reflection. 60–69: competent, objectives substantially achieved. Factors: complexity, report quality, professional issues incl. ethics, presentation. |
| York Computer Science PRCP scheme (2024) — https://york.ac.uk/media/computer-science/documents/PRCP%20Marking%20Criteria.pdf | Project report | Weights: exec summary 5, intro/background/literature 20, method/design/implementation 35, results/evaluation/conclusion 30, writing/referencing 10. Top band: key decisions discussed with alternatives; evaluation tied to self-defined success criteria; limitations fully discussed. |
| Glasgow James Watt School BEng project matrix — https://www.gla.ac.uk/media/Media_853695_smxx.pdf | Individual project | Report 65% of project. Technical/design narrative weighted 3× other report criteria. Top band: own-made figures integral to narrative; conclusions critically assess relevance in wider context. |
| Imperial Design & Professional Practice 2 final report — https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/DAPP2-Final-Report-Marking-Criteria-(1).pdf | **Group design report** | Seven aspects: writing/style, introduction, final design, discussion (evaluation against the product specification + team performance), group working (even distribution, evidence of communication), risk management, ethics. A band (70–84): substantial independent enquiry, purposeful reflection on device and group, strong risk and ethics. |
| Sheffield "Engineering You're Hired" — https://mee.group.shef.ac.uk/ProjectWeeks/2ndyear/assessment.html | Group design report + pitch | Sections: context, problem definition/specification, several concepts and the selection method, design details, project plan, evaluation of ethics/sustainability/inclusivity. |

Common pattern **[INFERENCE from the five sources]**: the technical design/implementation and results/evaluation sections carry roughly two-thirds of report marks; professional issues (risk, ethics, sustainability, teamwork) are fewer marks but are where groups drop them — as your 11/20 shows.

What separates 70+ from 60s in these descriptors:
- Decisions are *justified against alternatives*, not just described (York).
- Evaluation is measured against success criteria the team set itself (York) and the original specification (Imperial).
- Limitations are discussed fully, and reflection is objective and critical (Sussex, York).
- Figures are the team's own and carry the argument (Glasgow).
- Risk and ethics are substantive, not template-filling (Imperial).

### 4.2 Requirements traceability and V&V

- Verification asks whether the product was built right against its requirements; validation asks whether it is the right product for the customer's intended use. (https://www.nasa.gov/reference/5-3-product-verification/)
- Four recognised verification methods: analysis, inspection, demonstration, test. (same)
- A requirements verification matrix lists each "shall" with a unique ID and source and states how it is verified. (https://www.nasa.gov/reference/appendix-d-requirements-verification-matrix)
- EEE3035's own teaching aims name V&V skills. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)

**[INFERENCE] one-page table for Group 8** (columns): Req ID | Requirement ("shall", measurable) | MoSCoW | Source objective | Design element | Owner initials | Verification method (A/I/D/T) | Test ID | Pass criterion | Result ± uncertainty | Status. Headline row: "The tracker shall deliver net daily energy gain > 0 Wh over the fixed panel after subtracting all tracker consumption." Validation = does the outcome answer the client question (is tracking worth it at this scale in the UK?), including an honest "no, below X W/m²" if that is what the data says.

### 4.3 Quantitative results with uncertainty

Source for all: NPL Good Practice Guide 11 — https://www.npl.co.uk/getattachment/63c00201-a38d-44e5-8470-2440284c3dfe/gpg11_uncertainty.pdf?lang=en-GB (landing page https://www.npl.co.uk/gpgs/beginners-guide-measurement-uncertainty-gpg11)

- State a result as value ± uncertainty with coverage factor and confidence level (k = 2 for about 95%), and say how it was estimated.
- Type A = from repeated readings (standard deviation / √n); Type B = from datasheets, calibration, judgement (rectangular limits divided by √3).
- Combine independent standard uncertainties in quadrature; tabulate them in an uncertainty budget.

**[INFERENCE] for Group 8:** net gain is a *small difference of two large numbers*, so uncertainty decides whether the claim stands. Include: panel-to-panel mismatch (swap test or both-fixed calibration day), INA226/INA219 gain and offset from the datasheets, shunt tolerance, sampling interval and integration error, missing-data handling, and sky-condition dependence (report clear vs overcast days separately). A result such as "+x Wh/day ± y (k = 2), n days" is a first-class statement; "+18%" is not.

### 4.4 Modelling ("you can model this")

- PVGIS (European Commission JRC) has a tracking-PV tool that estimates monthly and annual output and in-plane irradiation for sun-tracking systems from multi-year radiation data; fixed and tracking output can both be requested through the API. (https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/pvgis-tools/tracking-pv-systems_en)
- The page describes grid-connected systems and does not list which axis types it supports — **[UNVERIFIED]** check the tool itself. Hourly radiation data are a separate PVGIS tool: https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/pvgis-tools/hourly-radiation_en (not read in detail).

**[INFERENCE]** Use PVGIS for Guildford to predict the fixed-vs-tracked gain by month, subtract measured P_use, and plot predicted break-even against measured days. A winter test window is the worst case; modelling lets you extrapolate honestly to an annual figure and state the assumption.

### 4.5 Risk register

- AHEP C9 wants a *process*: identify, evaluate, mitigate. (https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)
- EEE3035 wants the matrix compared with the brief's, and includes security risk. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- Imperial's group criteria reward understanding the *purpose* of the risk template, not just filling it in. (https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/DAPP2-Final-Report-Marking-Criteria-(1).pdf)

**[INFERENCE] columns:** ID | Category (technical / schedule / cost / safety / security / data / team) | Description (cause → event → effect) | L | I | Score | Mitigation | Owner | Trigger | Residual L×I | Status at brief | Status now | Did it occur? What happened? Then a 5×5 heat map "at brief" vs "at report", and three sentences on which risks materialised (e.g. servo idle draw eroding gain, weather-limited test days, cloud outage) and what the response cost. Include the marker's wind/roof loading point as a quantified risk with a simple wind-force estimate. **[UNVERIFIED]** no public APM page was retrieved for definitions (the APM URL tried returned 404); cite your lecture notes for L×I scales.

### 4.6 Project management evidence

- Marker's ODB feedback (from your brief): Gantt with work packages and critical path, tied to the text.
- 2023/4 mapping included C15, whose C-level wording covers project *and change* management, commercial context and legal matters including IP. (https://catalogue.surrey.ac.uk/2023-4/module/EEE3035 ; https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf)
- Imperial's group-working criterion looks for even work distribution and evidence of communication in shared notes. (Imperial DAPP2 report criteria URL above)

**[INFERENCE] minimum set:** WBS with numbered work packages (same numbers used in section headings and the Gantt); baseline vs actual Gantt with critical path highlighted and float stated; milestone table; change log (date, change, reason, impact on time/cost/scope, approver); budget vs actual against £125 with a bill of materials; minutes and action log in an appendix, referenced from the text by date.

### 4.7 Sustainability, SDG, economics

- C7 asks you to evaluate impact and *minimise adverse impact*; M7 extends to full life cycle. (Engineering Council table URL above)
- The report's group part must cover economic benefit and SDG alignment; circular economy is taught content. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)

**[INFERENCE]** Go beyond naming SDG 7: cite specific targets, give an energy-payback estimate for the extra tracker hardware (embodied energy vs annual net gain), a £/kWh-gained figure and scale argument (at what panel size does tracking pay?), and an end-of-life/repairability table.

### 4.8 Ethics, EDI, data management

- The brief's appendices (SAGE-HDR self-assessment, equality impact assessment, data management plan) are part of the module's method for global and digital capabilities. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- **[INFERENCE]** Update each for the final report and say what changed; link the data plan to the security risks (C10).

### 4.9 Individual contribution and reflection

- The individual half is your own design, implementation, results, findings against objectives, and reflection. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- LO6 asks for personal goals set and reflected on, as a route to CPD. (same)
- Gibbs' cycle gives six stages: description, feelings, evaluation, analysis, conclusion, action plan; the analysis stage is where meaning is added, and the action plan should say how the change will actually happen. (https://reflection.ed.ac.uk/reflectors-toolkit/reflecting-on-experience/gibbs-reflective-cycle)
- M16 asks for evaluation of own and team effectiveness. (Engineering Council table URL above)

**[INFERENCE]** Keep description to two sentences; spend the words on why, with evidence (a date, a decision, a number), and end with a specific CPD action. Each member should have one identifiable technical result with their initials on it.

### 4.10 Suggested 25-page structure **[INFERENCE — reconcile with the official template]**

| Section | Pages | Maps to |
|---|---|---|
| Executive summary incl. headline result ± uncertainty | 0.5 | C17 |
| Aim, SMART objectives, requirements + MoSCoW, LO/AHEP map | 2 | C5, module leader's "mandatory" |
| State of the art, technical landscape, TRL, economic benefit | 2.5 | Group criteria |
| Systems approach: architecture, interfaces, decision matrices, model/digital twin | 3 | C6, C13 |
| Individual sub-system sections (6 × ~1.75 pages, initialled) | 10.5 | Individual 50% |
| Integrated V&V: traceability matrix, results, uncertainty, model vs measured | 2.5 | C2, V&V |
| Project management, risk (then vs now), finance, quality/PDCA | 2 | C9, C10, C14, C15 |
| Sustainability, SDG, ethics, EDI, security, AI statement | 1 | C7, C8, C11, LO6 |
| Group reflection, conclusions against objectives, future work | 1 | C16, C18 |
| Appendices: AI log, minutes, full Gantt, full risk register, BoM, ethics/EIA/DMP, individual reflections if allowed | — | — |

---

## 5. Group presentation + live demo (25%)

### 5.1 What is marked

- Surrey: finished product, technical achievement, presentation skills; group on structure, aids, links between speakers; individual on voice, audibility, pace, timing. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- Imperial group presentation criteria: uncluttered labelled visuals; objectives stated up front; design decisions justified; strong narrative with signposting; neither over- nor under-running; speaking time shared evenly; natural rather than scripted delivery. (https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/DAPP2-Presentation-Marking-Criteria.pdf)
- Sheffield pitch criteria add Q&A: concise answers, evident topic knowledge, whole group contributing. (https://mee.group.shef.ac.uk/ProjectWeeks/2ndyear/assessment.html)
- Glasgow weights response to questions and technical content twice as heavily as slides or delivery. (https://www.gla.ac.uk/media/Media_853695_smxx.pdf)

### 5.2 Demo practice

- Aberystwyth warns demos often go wrong: rehearse well ahead on the actual hardware, check logins and server connections beforehand, and have a plan B such as slides or a video. (https://teaching.dcs.aber.ac.uk/docs/2022/MMP/information/demonstrations/preparation.html)
- Rehearse with someone unfamiliar with the work; decide must-show items and optional extras; lead with the most interesting result. (same)
- Don't show every feature; put the most important points first; be ready to discuss weaknesses and extensions; markers may ask to see and explain specific code. (https://teaching.dcs.aber.ac.uk/docs/2025/MMP/information/demonstrations/final-demo.html)
- Columbia's demo hints: keep a simpler fallback demo for network failure, show an architecture slide, avoid scrolling text, and have the demo draw performance graphs. (https://www.cs.columbia.edu/~hgs/etc/demo-hints.html)

### 5.3 Plan for Group 8 **[INFERENCE]**

- **Structure (adjust to the slot length in the brief — not public):** problem and one-sentence result → requirements and architecture → live demo → measured results with uncertainty and model comparison → PM/risk/sustainability in one slide each → lessons and future work → Q&A.
- **Demo in January indoors:** a lamp on an arm as the "sun"; tracker follows it; MOSFET visibly cuts servo power between moves; dashboard shows live P_track, P_fixed, P_use. State openly that lamp irradiance is not sunlight and that the energy claim rests on logged outdoor data.
- **Failure ladder:** (1) live cloud dashboard; (2) phone hotspot if eduroam blocks the ESP32; (3) serial/local plot with no cloud; (4) 60–90 s pre-recorded video; (5) screenshots and exported CSV. Spare servo, spare Nano ESP32 pre-flashed, charged power bank, printed wiring diagram.
- **Roles:** presenter per section with rehearsed handover lines (links between speakers are marked), demo operator, dashboard operator, timekeeper, Q&A lead who routes questions to the owner.
- **Q&A bank:** Is the gain statistically real? What is P_use by component? Why single-axis? Why photodiodes over an astronomical algorithm? What happens in overcast conditions? Does it scale? What would you change? What did AI get wrong? Wind loading? Cost per kWh gained?
- **Individual marks:** two timed full run-throughs, one recorded, checking audibility and pace per speaker.

---

## 6. Peer assessment

### 6.1 What is known for EEE3035

- Peer marking of group members influences the group component of the mark. (https://catalogue.surrey.ac.uk/2026-7/module/EEE3035)
- **[UNVERIFIED]** Tool, criteria, formula, caps and whether self-rating is included are not public.

### 6.2 How these schemes typically work

WebPA worked example (https://webpaproject.lboro.ac.uk/WorkedExample):
- Each rater's scores are normalised so everyone distributes the same total; each student's received fractions are summed into a score that averages 1.0 across the group.
- Individual mark = group mark × that score, or only a chosen proportion of the group mark is exposed to scaling (the "PA weighting").
- In the example with a group mark of 80 and half the mark peer-weighted, individuals range from about 74 to 99, and to roughly 51 for a non-submitter after a 10% penalty.
- Missing submissions are corrected for, and a non-completion penalty can be applied — **always submit your ratings**.
- Because scores are normalised, rating everyone equally leaves marks unchanged; inflating your own score has limited effect when others rate you lower.

Other UK practice:
- Imperial's group design module lets WebPA shift an individual's grade by up to 25%; e.g. 80 for the group could become 60 for a poorly rated member. Staff also look at shared notebooks and Teams channels. (https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/Engineering-Case-Study---Intergrating-Peer-and-Self-Assessment-into-Module-Group-Work-Assessment-Design---Summary.pdf)
- Sussex uses Buddycheck to compute individual weightings around the group mark. (https://staff.sussex.ac.uk/teaching/enhancement/support/assessment-design/peer-scoring-evaluation)
- Warwick Engineering's education group prefers additive components (output, individual contribution, group behaviour) moderated by the academic, rather than scaling around the average. (https://warwick.ac.uk/fac/sci/eng/research/grouplist/eerg/group_marking/)

### 6.3 Evidence each member should keep **[INFERENCE, consistent with reg 69 on individual contributions in group cases — B2 regs URL in §2.2]**

- Commit history / file version history under your own account; dated lab-book pages and photos.
- Minutes with attendance and an action log (action, owner, due, done date).
- Contribution matrix (work package × person, lead/support) agreed and signed off by all before submission.
- Your own AI log entries with initials.
- Messages showing reviews you gave and help you provided.
- A short private note per week of what you did — it feeds both the reflection and any peer-mark dispute.

Agree the contribution matrix *before* peer marking opens; surprises at that stage are what damage scores.

---

## Concrete checklist for Group 8

### Report (65%) — due Fri 11 Dec 2026, 4 pm

**Front matter and framing (group marks; module leader "mandatory")**
- [ ] One aim; 4–6 SMART objectives, each with a number and a date; each objective revisited by ID in the conclusion.
- [ ] Requirements table with unique IDs, "shall" wording, MoSCoW, verification method.
- [ ] LO / AHEP evidence map (LO1–6 and C2, C5–C11, C13, C14, C16–C18) with section numbers.
- [ ] Initials on every heading; contribution matrix.
- [ ] Page count 20–25 excluding appendices — check the brief for whether references/front matter count.

**Group technical content (catalogue: state of the art, economics, systems, SDG)**
- [ ] State-of-the-art comparison table with literature gain figures and the gap you address.
- [ ] Economic benefit: BoM vs £125, £/kWh gained, scaling/break-even argument.
- [ ] System architecture, interface table, at least two weighted decision matrices with rejected options.
- [ ] Model / "digital twin": PVGIS-based prediction vs measurement, assumptions stated.
- [ ] TRL at start and end.

**Individual sections (50% individual)**
- [ ] Each member: design rationale → implementation → test → result with uncertainty → limitation → what I would change.
- [ ] Own figures, not web images.
- [ ] Individual reflection using a named model, ending in a CPD action; personal goal set vs achieved.

**V&V and results (largest mark block in comparable rubrics)**
- [ ] Traceability matrix requirement → design → test → result → pass/fail.
- [ ] Net energy gain stated with ± uncertainty, k and n days; P_use broken down by component.
- [ ] Uncertainty budget; both-panels-fixed calibration or swap test to quantify mismatch.
- [ ] Results split by sky condition; honest statement if gain is negative or not significant.
- [ ] Limitations paragraph: winter window, small panel, lamp vs sun, sample size.

**Project management and risk (your 11/20 area; LO3)**
- [ ] WBS-numbered Gantt, baseline vs actual, critical path highlighted, referenced in the text.
- [ ] Risk register with L×I before/after, residual, owners; heat map at brief vs now; which risks occurred.
- [ ] Security risks (C10) and wind/roof loading risk quantified.
- [ ] Change log; minutes and action log in appendix.
- [ ] Financial plan with costings, budget vs actual.
- [ ] Quality: PDCA example, version control, test procedures.

**Professional issues**
- [ ] SDG 7 targets; life-cycle/energy payback; end-of-life plan.
- [ ] One ethical dilemma analysed against the Statement of Ethical Principles.
- [ ] Updated SAGE-HDR, equality impact assessment, data management plan — say what changed.

**AI (LO6; misconduct exposure)**
- [ ] AI statement in the main body: tools, versions, purposes, extent.
- [ ] Verbatim log appendix: prompt, raw output, verification, kept/changed/rejected, section, initials, reflection.
- [ ] At least two worked examples where AI was wrong and how you caught it; a prompt-improvement example.
- [ ] Pre-AI drafts archived by each member.
- [ ] Confirm required referencing format and permitted tools on SurreyLearn.
- [ ] Every member submits to Turnitin.

### Presentation + demo (25%) — Mon 25 Jan 2027

- [ ] Objectives and headline result in the first minute.
- [ ] One message per slide, labelled graphs, own photos.
- [ ] Scripted handover lines; equal speaking time.
- [ ] Indoor "sun" rig; live dashboard; visible servo power-gating.
- [ ] Failure ladder tested: hotspot, offline plot, video, screenshots; spares packed.
- [ ] Two timed rehearsals, one in front of outsiders, one recorded.
- [ ] Q&A bank with an owner per topic; everyone answers at least once.
- [ ] Slide on what went wrong and what was learned.

### Peer marking

- [ ] Contribution matrix agreed before marking opens.
- [ ] Each member keeps commits, minutes, action log, lab-book evidence.
- [ ] Everyone submits ratings on time.

### Questions to put to the module leader / check on SurreyLearn

1. Is there a published rubric and weighting for the report and presentation?
2. What exactly is meant by "AI digital twin"?
3. Required AI referencing format and where the log goes; do appendices count toward any limit?
4. Presentation slot length, demo/Q&A split, room, and network access for an ESP32.
5. Peer-marking tool, criteria and how far it can move the group component.

---

## Sources

**Surrey**
- EEE3035 module catalogue 2026/7 — https://catalogue.surrey.ac.uk/2026-7/module/EEE3035
- EEE3035 module catalogue 2023/4 — https://catalogue.surrey.ac.uk/2023-4/module/EEE3035
- EEE3035 other years (not read) — https://catalogue.surrey.ac.uk/2025-6/module/EEE3035 ; https://catalogue.surrey.ac.uk/2027-8/module/EEE3035
- Electronic Engineering BEng/MEng course page (accreditation) — https://www.surrey.ac.uk/undergraduate/electronic-engineering/2027
- Using AI at Surrey — https://my.surrey.ac.uk/using-ai-surrey
- AI policy and guidance (AI in Education Framework) — https://my.surrey.ac.uk/node/12685
- Help article: advice on using AI responsibly — https://help.surrey.ac.uk/article/where-can-i-find-help-and-advice-about-using-artificial-intelligence-responsibly-my-work
- Help article: what is academic misconduct — https://help.surrey.ac.uk/article/what-academic-misconduct
- B2 Regulations for Academic Misconduct 2026/27 — https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf
- Generative AI Procedure v1.0 (staff-scoped) — https://www.surrey.ac.uk/sites/default/files/2025-12/generative-ai-procedure.pdf

**Accreditation and professional**
- Engineering Council, AHEP4 defining characteristics and learning outcomes table — https://www.engc.org.uk/media/4456/ahep-fourth-edition-defining-characteristics-and-learning-outcomes-table.pdf
- IET, AHEP4: the small print for HEIs — https://www.theiet.org/media/10095/ahep4-the-small-print-for-heis.pdf
- Engineering Council, professional ethics / Statement of Ethical Principles — https://www.engc.org.uk/professional-ethics

**AI acknowledgement practice**
- Loughborough, acknowledging/describing/referencing GenAI — https://lboro.ac.uk/students/handbook/assessments/coursework-feedback/generative-ai/referencing-gen-ai/ ; https://www.lboro.ac.uk/students/handbook/assessments/assessment-information/generative-ai/
- UCL Library, Harvard: generative AI — https://library-guides.ucl.ac.uk/harvard/generative-ai
- York, referencing generative AI (IEEE and Harvard) — https://subjectguides.york.ac.uk/referencing-style-guides/generative-ai
- Birmingham, acknowledging and citing GenAI — https://www.birmingham.ac.uk/libraries/education-excellence/gai/acknowledging-gai-by-students
- Cambridge SHSS, template declaration — https://www.cshss.cam.ac.uk/education/generative-artificial-intelligence-ai-and-scholarship/template-declaration-use-generative
- King's College London, student guidance — https://www.kcl.ac.uk/about/strategy/learning-and-teaching/ai-guidance/student-guidance
- Monash, acknowledging the use of AI — https://www.monash.edu/student-academic-success/ai-hub/acknowledging-the-use-of-ai
- Russell Group principles — https://russellgroup.ac.uk/policy/policy-briefings/principles-use-generative-ai-tools-education

**Marking criteria elsewhere**
- Sussex, report marking criteria — https://sussex.ac.uk/ei/internal/forstudents/informatics/undergraduate/finalyearprojects/reportmarkingcriteria
- York, PRCP marking criteria — https://york.ac.uk/media/computer-science/documents/PRCP%20Marking%20Criteria.pdf
- Glasgow, BEng individual project assessment matrix — https://www.gla.ac.uk/media/Media_853695_smxx.pdf
- Imperial, DAPP2 final report criteria — https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/DAPP2-Final-Report-Marking-Criteria-(1).pdf
- Imperial, DAPP2 presentation criteria — https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/DAPP2-Presentation-Marking-Criteria.pdf
- Sheffield, Engineering You're Hired assessment — https://mee.group.shef.ac.uk/ProjectWeeks/2ndyear/assessment.html

**Methods**
- NASA SE Handbook, product verification — https://www.nasa.gov/reference/5-3-product-verification/
- NASA SE Handbook, Appendix D requirements verification matrix — https://www.nasa.gov/reference/appendix-d-requirements-verification-matrix
- NPL GPG11, beginner's guide to uncertainty — https://www.npl.co.uk/gpgs/beginners-guide-measurement-uncertainty-gpg11 ; PDF https://www.npl.co.uk/getattachment/63c00201-a38d-44e5-8470-2440284c3dfe/gpg11_uncertainty.pdf?lang=en-GB
- PVGIS tracking PV tool — https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/pvgis-tools/tracking-pv-systems_en
- PVGIS hourly radiation (not read in detail) — https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/pvgis-tools/hourly-radiation_en
- Edinburgh Reflection Toolkit, Gibbs' cycle — https://reflection.ed.ac.uk/reflectors-toolkit/reflecting-on-experience/gibbs-reflective-cycle

**Presentation and demo**
- Aberystwyth, demonstration preparation — https://teaching.dcs.aber.ac.uk/docs/2022/MMP/information/demonstrations/preparation.html
- Aberystwyth, final demonstration — https://teaching.dcs.aber.ac.uk/docs/2025/MMP/information/demonstrations/final-demo.html
- Columbia, hints for presenting demos (non-UK) — https://www.cs.columbia.edu/~hgs/etc/demo-hints.html

**Peer assessment**
- WebPA worked example of the scoring algorithm — https://webpaproject.lboro.ac.uk/WorkedExample
- Imperial, peer and self assessment case study — https://imperial.ac.uk/media/imperial-college/staff/education-development-unit/public/Engineering-Case-Study---Intergrating-Peer-and-Self-Assessment-into-Module-Group-Work-Assessment-Design---Summary.pdf
- Sussex, peer scoring and Buddycheck — https://staff.sussex.ac.uk/teaching/enhancement/support/assessment-design/peer-scoring-evaluation
- Warwick Engineering, group marking — https://warwick.ac.uk/fac/sci/eng/research/grouplist/eerg/group_marking/

**Limitations of this research**
- Web pages were read through an automated summariser, so paragraph numbers and wording should be spot-checked against the originals before being quoted in the report.
- No SurreyLearn, module handbook or Surrey Library referencing content was accessible.
- No APM source was retrieved; critical-path and risk-scale definitions should be cited from lecture notes or the APM Body of Knowledge directly.
