# Group 8: Chapter 5 draft, critical evaluation of AI use

> **AI-assisted draft (Claude, 30 Nov 2026) for the group to rewrite; each example must be confirmed by the member it concerns before it goes in; log this use.**

Notes for the editors (delete before submission):

- Square brackets in capitals mark what is unknown or unconfirmed. `[D-n]` cites the group's own records, listed at the end; `[n]` cites external sources.
- The brief asks for at least one page (typically 1–1.5) [4]. The main text below is about 840 words, roughly 1.3 pages at 11 pt, excluding the table.
- Nothing AI-built has run on the real board yet. Update part (3) and the last paragraph of part (2) after the 3 Dec lab.

<!-- MAIN TEXT START -->

## 5.x Critical evaluation of AI use [INITIALS]

**(1) How AI was used.** Four members are known to have used generative AI. AM used Claude (Anthropic; Opus 5.5 leading Fable 5.2 agents, in agent mode with browser access) on 13, 19 and 30 Nov to build and test the data link, dashboard and energy model, and to draft documents [D-1]–[D-5]. AA used ChatGPT on 27 Nov for the photodiode circuit and to review CO's firmware [D-7]. LA used Claude on 26 Nov for the lamp-arc test figure and a test-case table [D-7]. CO has three entries in the Notion AI log [TOOL AND PURPOSE: CO TO CONFIRM]. AO and CH: [NO USE RECORDED; CONFIRM]. University Copilot or myAI: [NONE RECORDED; CONFIRM]. The module recommends those two and advises against unverified agents [D-1], so AM's agent use is declared in full.

**(2) Where it helped.** AI was fastest at producing working, tested software. In one session on 13 Nov the data contract, upload firmware, nightly analysis and dashboard were built, and the dashboard read the real ThingSpeak channels the same day (simulated data), with 129 of 129 end-to-end checks passing [D-1]. On 30 Nov a drop-in transmission module for CO's firmware was written, compiled for two platform versions and given 176 host-test checks in one session [D-5]. A session of about 2 h 20 min on 19 Nov produced a bottom-up power budget and a checked 63-entry reference list [D-2]. The gain was partly wasted: the group did not adopt the AI-built tracker firmware, so the transmission code was written a second time for CO's code [D-7].

**(3) Where it was wrong.** Eight cases, each traceable in Appendix C (Table 5.x):

1. *Unsafe wiring advice.* A Claude agent advised feeding 5 V into the Nano ESP32's VBUS pin. Arduino's documentation showed VBUS is an output [3]; the runbook was corrected to USB-C power before anything was wired [D-2].
2. *Flawed calculation.* The first energy estimate for the electronics, 2.3 Wh/day (+14 % net gain a year), left out converter loss, the power LED, photodiode bias and the driver. A second, bottom-up model gave 3.11 Wh/day (+9 %) [D-2].
3. *Misleading summary.* With no rubric published, Claude reconstructed the marking criteria and a 20–25-page budget (about 1.8 pages each). The official structure of 23 Nov set 35–40 pages [4]; AM's sections were redrafted [D-5].
4. *Faulty code that passed its own tests.* An independent review agent found five measurement bugs in the AI-written transmission module: P_use sampled in phase with the servo step, so move current was never seen; a reconnecting sensor logged as 0 mW; data-link fault codes masking sensor faults; servo hunting not flagged; and the radio left on after a failed connection [D-6]. All 126 checks written by the same AI had passed. The first would have overstated net gain, our headline result, with no fault code. All five were fixed [D-5].
5. *Poor source.* LA's Claude-proposed test table cited a blog (scienceguru.blog) for paper diffusing light. A source check caught it; it will be replaced by [STANDARD OR PAPER: LA TO CONFIRM] [D-7].
6. *Unverified component values.* ChatGPT advised 10 kΩ photodiode resistors; the working build uses 200 kΩ. Neither value has been justified by measurement [AA, CO TO CONFIRM] [D-7].
7. *Partly right, and overstated in the retelling.* ChatGPT (27 Nov) and Claude (30 Nov) both found that CO's servo routine limits the current position instead of the target and has no deadband. The code confirms both [D-8]. However, the first costs at most one degree, and a one-line summary passed around the group overstated it as the servo "chasing targets past its limits". CO rejected that wording (30 Nov) and pointed out that the servo already sits at the middle of the panel, which ruled out the AI's first suggestion for the shaking. The deadband finding stands. Lesson: an AI review passed on as a bare verdict, without the code line and its size of effect, invites a defensive response; [FIX STATUS: CO TO CONFIRM].
8. *Overstated citation.* A drafting agent cited IEC 61724-1 as the standard for calibrating two panels side by side. The standard's published abstract and contents cover monitoring classes, measurement uncertainty and the monitoring equipment's own consumption, not that method, so the claim was narrowed before use [D-9].

**(4) Verification, integrity and referencing.** Compilers, tests, datasheets and primary sources caught errors; an AI's own tests did not. A second AI reviewing the first found real defects, but that is not human verification: the "checked by AM personally" sections of the logs are still blank, and nothing AI-built has yet run on the board [D-5]. The Notion log holds six entries and omits the 26–27 Nov uses [D-7]; all will be back-filled, and Appendix C gives the verbatim prompts and full outputs. Surrey's regulations treat undeclared AI assistance, and AI output passed off as original, as misconduct, and the Declaration of Originality requires AI-generated content to be acknowledged and earlier drafts supplied on request [1], [2]. Each member therefore keeps their pre-AI drafts, writes in their own words, and signs the declaration in [SECTION]. AI tools are cited as software [5], [6], with each use indexed to Appendix C [FORMAT: CONFIRM WITH MODULE LEADER]. Costs: Claude £[X] for [N] months (AM, plan [X]); ChatGPT £[X] (AA); both are in the costing (Section 5.x). Time spent prompting, checking and correcting AI output is in the man-hours table: AA [X] h, AM [X] h, CO [X] h, LA [X] h.

<!-- MAIN TEXT END -->

**Table 5.x: AI incidents** (full prompts and outputs: Appendix C)

| # | Example | Member | Tool | Error type | How detected | Consequence avoided |
|---|---|---|---|---|---|---|
| 1 | 5 V into the VBUS pin | AM | Claude agent | Poor engineering assumption | Arduino documentation, same day [3] | Mis-powered or damaged board |
| 2 | 2.3 vs 3.11 Wh/day | AM | Claude | Flawed calculation (omitted loads) | Second, bottom-up calculation | Net gain overstated (+14 % vs +9 % a year) |
| 3 | Criteria assumed 20–25 pages | AM | Claude agents | Misleading summary (reconstruction presented as a plan) | Primary source: official structure, 23 Nov [4] | Report planned at about half the required length |
| 4 | Five measurement bugs in the transmission module | AM | Claude (author); separate Claude agent (reviewer) | Faulty code; tests blind to it | Independent review, then new tests (126 to 176 checks) | P_use read low and net gain high; silent 0 mW data; hidden faults |
| 5 | Blog cited in the test plan | LA | Claude | Low-quality source | Source check | Weak reference in Chapter 4 |
| 6 | 10 kΩ photodiode resistors | AA | ChatGPT | Unverified component value | Compared with CO's working circuit (200 kΩ) | [OPEN: value to be set by measurement] |
| 7 | Constrain and deadband findings; one effect overstated in a summary | AA, AM, CO | ChatGPT, Claude | Overstated severity; first shaking suggestion ruled out by CO | Code reading at commit 77558f0 and two builds, 30 Nov; CO's reply in the chat | [CO TO CONFIRM: deadband added?] Servo hunting and wasted energy |
| 8 | IEC 61724-1 cited for a method it does not contain | AM | Claude agent (drafting) | Overstated source | Abstract and contents of the standard checked | A false claim of standards compliance in Chapter 4 |

**Advice to a group redoing this project**

- Log every AI use on the day, with the prompt and raw output; reconstructing the log in week 10 is slower and leaves gaps.
- Never let the tool that wrote something be the only thing that checks it: use a datasheet, a measurement, or a reviewer (human or a separate AI) that did not write it.
- Judge an AI finding on the evidence, not on who or what produced it; AI output the rest of the team has not read is not a shared asset.

## Items to confirm before use

| Who | What |
|---|---|
| AM | Examples 1–4; Claude plan, months and cost; hours; what was checked personally (log sections are blank); whether the 2.3 Wh/day figure was itself AI-produced (the logs imply it, they do not state it) |
| AA | ChatGPT prompts and outputs of 27 Nov (both); free or paid tier; hours; exact resistor and capacitor advice |
| CO | The three Notion AI entries (tool, purpose); 200 kΩ value and its basis; that he is content for example 7 to appear as reworded on 30 Nov, and whether the deadband is in the code |
| LA | Claude prompts and outputs of 26 Nov; the blog citation and its replacement; plan and cost; hours |
| AO, CH | Whether any AI was used |
| Group | Referencing format for AI (ask the module leader; no public Surrey format was found); whether the public repository and channels are minuted against the DMP |

## References

External (IEEE):

[1] University of Surrey, "B2: Regulations for academic misconduct, academic year 2026/27," regs. 14, 18, 19(vi), 20(i), 69. Accessed: Nov. 30, 2026. [Online]. Available: https://www.surrey.ac.uk/sites/default/files/2026-09/B2-regulations-for-academic-misconduct-2026-27.pdf

[2] University of Surrey, "What is academic misconduct?" MySurrey Help. Accessed: Nov. 30, 2026. [Online]. Available: https://help.surrey.ac.uk/article/what-academic-misconduct

[3] Arduino, "Arduino Nano ESP32 product reference manual (ABX00083)." [Online]. Available: https://docs.arduino.cc/resources/datasheets/ABX00083-datasheet.pdf [NOT RE-OPENED FOR THIS DRAFT: taken from the 19 Nov log; AM to re-check the page and add the access date]

[4] V. Stolojan, "Project document: Group report structure and assessment criteria 2026-27," EEE3035, Univ. of Surrey, SurreyLearn, Nov. 23, 2026. [AUTHOR AND TITLE: CONFIRM AGAINST THE PDF]

[5] Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model. Accessed: Nov. 13, 19 and 30, 2026. [Online]. Available: https://claude.ai

[6] OpenAI, "ChatGPT" [MODEL AND VERSION: AA TO CONFIRM], large language model. Accessed: Nov. 27, 2026. [Online]. Available: https://chatgpt.com

Group records (to become Appendix C entries):

- [D-1] `docs/AI_LOG_ENTRY_2026-11-13.md`
- [D-2] `docs/AI_LOG_ENTRY_2026-11-19.md`
- [D-3] `docs/AI_LOG_ENTRY_2026-11-19b.md`
- [D-4] `docs/AI_LOG_ENTRY_2026-11-19c.md`
- [D-5] `docs/AI_LOG_ENTRY_2026-11-30.md`
- [D-6] `docs/research/review_transmission_2026-11-30.md`
- [D-7] `docs/report/GROUP_CH2_CH5_EVIDENCE_PACK.md`, Chapter 5 section (built on 30 Nov from the group chat of 26–27 Nov and the Notion AI-usage database)
- [D-8] `firmware/integration_chimdi/REVIEW_77558f0.md`
- [D-9] `docs/AI_LOG_ENTRY_2026-11-30b.md` (results pipeline and draft checks, 30 Nov)
