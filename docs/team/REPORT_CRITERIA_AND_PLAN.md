# Final report: the official criteria (23 Nov) and our plan to Fri 11 Dec

30 Nov 2026 · AM. Source: SurreyLearn > Course Materials > All project resources > "Project Document – Group report structure and assessment criteria 2026-27", posted by Vlad on 23 Nov. **It replaces the criteria reconstructed in the [marks playbook](MARKS_PLAYBOOK.md) wherever they disagree.** Owners below are proposals until the group agrees them.

## What changed from what we assumed

| | We assumed (playbook, 19 Nov) | Official (23 Nov) |
| --- | --- | --- |
| Length | 20–25 pages + appendices | **Main body (Ch 1–5) 35–40 pages**, excluding front page, contents, abstract, references, appendices. Main-body **word count on the contents page** |
| Individual part | ~1.8 pages each | **Ch 3 + Ch 4 = 20–24 pages, about 4 pages per student.** Every sub-section, figure and design/test block carries initials. Unattributed material in Ch 3/4 gets **no individual credit** |
| Group marks | spread over the report | **Ch 2 alone is 60 % of the group mark.** Structure 20 %, project management and weekly-meeting documentation 20 % |
| AI | full log | Ch 5 needs **at least 1 page (typically 1–1.5)** critically evaluating our AI use, with concrete examples (faulty code, wrong calculations, misleading summaries). Full prompts and outputs go in an appendix |
| Appendices | optional | **Required: ALL weekly meeting summaries and the risk register** |
| Fonts | – | Body and table text ≥ 11 pt; figure text and captions ≥ 10 pt (11 preferred) |
| File | – | **"Group 8 Final Group Report.pdf"**. Everyone uploads the same file by **4 pm Fri 11 Dec**. Uploading = agreeing the contribution split |
| Editor | – | Optional: declare editor(s) in the Ch 1 table; 10 % of the individual-report-contribution weight moves to them |

## Where the marks are

The report is 65 % of the module. Its two halves break down like this:

| Part of the report mark | Weight in the report | Share of the module mark | Marked on |
| --- | --- | --- | --- |
| **Individual technical contribution** (Ch 3/4 with your initials) | 40 % | **26 %** | Your design, execution and analysis, personal project management, results against your own objectives |
| **Ch 2 group contextualisation** | 30 % | **19.5 %** | State of the art + economic benefit; systems-engineering approach (system-level specs, work packages/objectives); sustainability in the SDG framework |
| Group project management and planning | 10 % | 6.5 % | Integrated planning, weekly-meeting documentation (minutes, Gantt, risk) |
| Group report structure | 10 % | 6.5 % | How chapters link, uniform figures and data, citation presentation and coverage |
| Individual report contribution | 10 % | 6.5 % | Writing, figures, tables and code in your own parts |

Group marks are scaled by peer marking: each of us scores the others −5…+5, summing to zero, by 12:00 Mon 25 Jan.

**So the two things that decide most of everyone's mark are Ch 2 (shared) and each person's own 4 pages of Ch 3/4.** Two examiners mark independently. Decorative figures and filler lower the engineering-judgement marks.

Inconsistencies in the PDF: one sentence says 58 % group / 42 % individual, while the table gives 55/45. Another says the report is 50 % of the module, while the table gives 65 %. We follow the table. One email to Vlad would settle it.

## Page budget (35–40 pages): a proposal

| Chapter | Who is marked | Pages | Notes |
| --- | --- | --- | --- |
| 1 Introduction | group | 3 | Societal and human context; customer and need; **contribution table with each member's sections and personal goals** (must match the contents page) |
| 2 Context, systems engineering, sustainability | group | **6–7** | Worth 60 % of the group mark, so use the full budget. Benchmark table with prices, £ per extra kWh vs adding a panel, SMART objectives → work packages → requirements → tests, SDG 7/12 |
| 3 + 4 Design and results | individual | 24 | 4 pages each, every block initialled (allocation below) |
| 5 Project management and reflection | group + individual | 5 | Findings against objectives; group and individual reflection; risk matrix vs the brief; final costing incl. free items and man-hours; **≥1 page AI evaluation** |
| **Total** | | **38–39** | Leaves 1–2 pages of slack |

### Ch 3/4 allocation mapped onto Lem's skeleton (proposal)

| Member | Ch 3 (design) | Ch 4 (results) |
| --- | --- | --- |
| AM | 3.1 Energy model (E0); 3.2.6 Data host; 3.5 Firmware: data link and integration into CO's firmware; 3.6 Data pipeline and dashboard | 4.3.6 Data path (V&V F7–F9); 4.5 Energy gained vs energy cost (model vs measured P_use) |
| CO | 3.2.2 Sun sensing (sensor count, weighted average); 3.5 Firmware: tracking control | 4.3.3 Sensor count; 4.3.5 Tracked vs fixed (with AO) |
| CH | 3.2.3 Actuator (servo sizing: torque, balance); 3.3 Mechanical design and mounting; 3.4.2 Frame and mechanism | 4.3.4 Holding torque and wind |
| AA | 3.2.4 Power; 3.4.1 Electronics (schematic, PCB) | 4.3.2 Tracker energy (P_use by state, with AM) |
| AO | PV panels and test loads (panel I–V, 15 Ω choice) | 4.3.1 Panel matching (calibration run 900); 4.3.7 Outdoor days |
| LA | 3.2.1 Concept; 3.2.5 Microcontroller | 4.1 Test methodology; 4.2 Test plan; 4.4 Measured vs modelled; 4.7 Limitations; editor (if agreed) |

Group chapters (1, 2, 5) are group-marked, but sub-sections can carry initials, so name who drafted what.

## The plan to Fri 11 Dec

| When | Who | What |
| --- | --- | --- |
| **Mon 30 Nov – Tue 1 Dec** | LA + all | Agree this allocation, the page budget and an editor. Put initials into the skeleton's contents page |
| Mon 30 Nov – Tue 1 Dec | LA | Back-fill the **missing minutes for 25/11 and 26/11** from the chat (date, who attended, decisions, actions); every weekly meeting must be in Appendix A |
| Tue 1 Dec | CO + AM | CO reviews AM's `am/transmission` branch (data link for his firmware) and the [firmware review](../../firmware/integration_chimdi/REVIEW_77558f0.md); merge what he agrees with |
| Tue 1 Dec | CH | Balance the panel about the axis (counterweight); re-test the shaking. Ask Lawrence for a metal-gear servo from lab stock before buying one |
| Tue 1 Dec | AA | Decide on the PCB: fabrication plus shipping rarely fits before 10 Dec, so the report can present it as designed, checked and costed. Ordering is a group decision against the £4.73 left |
| Wed 2 Dec | CO, AM (+ anyone) | Flash the integrated firmware; bench steps D1–D6 (Wi-Fi, keys, channel map, level, dark threshold, first real upload to the dashboard) |
| **Thu 3 Dec lab** | all | D7: calibration run 900 (both panels fixed, 30–60 min), then tracking runs 1–5 at the agreed lamp positions. Measure P_use while idle, moving and uploading; check pointing error with the inclinometer; photos of everything; **minutes** |
| Fri 4 Dec | each owner | **First drafts of every section in Lem's .docx**, in your own words, initialled |
| Sat 5 – Mon 7 Dec | pairs | Swap and peer-review sections (the brief recommends it); figures to one style; IEEE references checked |
| **Tue 8 Dec** | LA | Results freeze: no new data after this |
| Thu 10 Dec lab | all | Re-tests only if something is missing; finish Ch 5 (costing, man-hours, risk matrix vs the brief, reflections, AI page); test the PDF export (Sample 2 shipped with "Error! Bookmark not defined") |
| **Fri 11 Dec, by 12:00** | LA | Final PDF "Group 8 Final Group Report.pdf". **Everyone uploads it before 4 pm** and checks the Turnitin receipt |

## Risks to the mark right now

| Risk | Why it matters | Do this |
| --- | --- | --- |
| No real data yet | Ch 4 is individual and needs results | Plan Thu 3 Dec around data. The dashboard and ThingSpeak keep every minute; a calibration run before the tracked runs |
| Sections without initials | No individual credit in Ch 3/4 | Initials on every heading, figure and table; the Ch 1 table must match the contents page |
| Missing minutes (25/11, 26/11) | PM is 20 % of the group mark and Appendix A must be complete | LA back-fills from the chat this week |
| Thin AI log (6 entries) | Ch 5 needs ≥1 page of concrete examples; Vlad checks the log strictly | Everyone logs their own sessions (e.g. AA's ChatGPT reviews of 27 Nov, Lem's Claude test plan of 26 Nov) |
| **Report drafts in a public GitHub repo** | Turnitin checks the public web; text from AM's public drafts could flag the final report as matching | Before 11 Dec, take the report drafts out of the public repo, or make the repo private. The group decides |
| Two firmware stacks | Confusion about what runs on the board | The board runs CO's firmware plus AM's data link; AM's full firmware stays as the tested reference |
| Servo shaking | No tracking results | Balance first (free), then deadband, then a stronger servo |

## Presentation and demo (Mon 25 Jan)

At most 20 minutes in total: up to 15 minutes of talk, a **5-minute demonstration of the app/website**, then a few questions. Everyone presents live. The group mark covers structure, visual aids and links between speakers; the individual mark covers voice, audibility, pace and timing. The demo is the dashboard, so AM leads it. Have a back-up ready: a screen recording, a CSV export and the `?demo=1` simulated view, in case the Wi-Fi or the lamp fails.

## Vlad's example Gantt (20 Nov)

Objectives are work packages (WP1, WP2, …), each split into tasks. Milestones (M1…) and deliverables (D1…) are marked on the bars, and arrows show dependencies. Underneath goes a milestone table: reference, title, work package, responsibility, due date, cost to milestone (£). Rebuild our Gantt in exactly this format: it is the clearest way to recover the 11/20 we got for project management in the brief.
