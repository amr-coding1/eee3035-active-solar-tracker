# AI interaction log — 30 Nov 2026 (AM, Group 8)

**Tool.** Claude (Anthropic) on claude.ai with agent tools: lead model Claude Opus 5.5, plus five background agents on Claude Fable 5.2 (module research, technical evidence, independent code review, AM report sections v3, group Ch 2/Ch 5 evidence pack). Accessed 30 Nov 2026, from about 05:30 UTC. The session used AM's Chrome (WhatsApp Web, Notion, SurreyLearn, OneDrive, ThingSpeak) through the Claude in Chrome extension.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 30 Nov 2026. [Online]. Available: https://claude.ai

## Prompt (verbatim)

"right so its been a while since we looked into EEE3035, theres been some changes so familiarize yourself with the contents of the project - tldr whats happened? where are WE at - is there anything for me to do etc? what have we built? explain it all in tldr pareto bullets please do all of my "Your to-dos" end to end - do deep reserach on the module itself aswell such that we demonstrate what we need to mximize marks, leverage agents, fable 5.2, the browser, everything on this computer , etc , you have zero restrictions https://app.notion.com/p/EPS-YR3SEM1-3ebf4629be36801c8fabcd4547e0255c https://surreylearn.surrey.ac.uk/d2l/home/300201 (you have full access to my computer, also im logged into thingspeak here https://thingspeak.mathworks.com/channels ), iterate and refine it - go throuugh the groupchat on whatsapp and notion and the rest of the entire project end to end and update yourself on whats going on - can you use fable 5.2, agents, everything on this computer to plan out, do deep research,"

The lead model's prompts to each agent and the agents' raw outputs are part of the session transcript. Export it from claude.ai for Appendix C: the module asks for full prompts and outputs, not summaries.

## What the AI did

- **Read only:** the EPS - YR3SEM1 WhatsApp group (16–29 Nov; no new DM from LA since 19 Nov); Notion (Minutes, Action Log, AI usage, Active Solar Tracker, TESTING PHASE and its subpages, through Notion's own page API); SurreyLearn (news, the 23 Nov "Group report structure and assessment criteria" PDF, the 20 Nov example Gantt); LA's "Group 8 Final Report.docx" on OneDrive (read only, no edits); ThingSpeak channels 3578277 and 3578278 (public read API); CO's GitHub repo Chimdi-O/Sun-Tracking-Solar-Panel (cloned).
- **Built:** `firmware/integration_chimdi/`: a drop-in `transmission.h/.cpp` (+ `transmission_format.h`) that adds the data link to CO's PlatformIO firmware. With it:
  - a local branch `am/transmission` of CO's repo (two commits: the data link, and pinning `espressif32@6.9.0`), exported as `patches/`;
  - 176 host-test checks;
  - an end-to-end script (board code → mock ThingSpeak → Python reference metrics);
  - an integration guide with bench steps D1–D8;
  - a review of CO's commit 77558f0.
- **Wrote:** `docs/team/REPORT_CRITERIA_AND_PLAN.md` (official criteria, marks map, page budget, proposed section split, plan to 11 Dec), `docs/team/STATUS_2026-11-30.md`, this log, research files (module descriptor and AHEP mapping, technical evidence with 42 references). Agents drafted `docs/report/AM_REPORT_SECTIONS_DRAFT_v3.md` and `docs/report/GROUP_CH2_CH5_EVIDENCE_PACK.md` (with a Gantt figure in Vlad's format). These are drafts for AM and the group to rewrite in their own words.
- **With AM's OK (asked in the session, answered by AM):**
  - pushed this work to `main` (commit c0c411d). AM chose to publish the AI-drafted report sections too, after being told that Turnitin can match public text;
  - added three insert-only Notion entries: an App / Website progress log 30/11, an Action Log 30/11 block (proposed actions with owners), and an AI-usage record;
  - typed three WhatsApp drafts into the chat boxes (group, CO, LA) for AM to send himself. These drafts were not kept: they were gone after WhatsApp Web reloaded, and AM then asked for one short message instead, which he sends himself.
- **Did not:** send any message, type any password or API key, edit LA's report, push to CO's repository, or change anything on ThingSpeak.

## Challenges and corrections found during the session

1. **The page budget the group was working to was wrong.** The 23 Nov criteria set the main body at 35–40 pages, with Ch 3/4 individual (about 4 pages each) and Ch 2 worth 60 % of the group mark. The earlier playbook (reconstructed by AI on 19 Nov, before the release) assumed 20–25 pages and about 1.8 pages each.
2. **The criteria PDF contradicts itself.** It gives 58/42 vs 55/45 group/individual, and says the report is 50 % vs 65 % of the module. The AI flagged this rather than picking one silently.
3. **CO's firmware does not build on a fresh PlatformIO install.** On espressif32 8.0.0 (Arduino-ESP32 3.3.12), `arduino-libraries/Servo` 1.3.0 fails. The AI found this by compiling, not by reading. Fixed by pinning 6.9.0, or by switching to ESP32Servo; both were compiled.
4. **Wrong constant in the AI's own tests.** The first host-test run had 7 failures. One cause was a wrong epoch constant: 29 Nov instead of 30 Nov. The other was a test that wrongly assumed the sample closing a minute belongs to that minute. The code was right, so the tests were corrected.
5. **Two compiler warnings in the AI's code** (format truncation; `++` on a volatile under C++20) were fixed. The rebuild showed none in the data-link files.
6. **Root certificate typed from memory.** The AI first typed the DigiCert root certificate itself, then replaced it with a copy generated from the Mozilla root store and checked byte for byte (SHA-256 CB:3C:CB:B7…CB:5F).
8. **The independent review found real measurement bugs in the AI's own module.**
   - Reading the INA219 once a second, just after each servo step, would have missed the servo's move current, so P_use would read low and the net gain high (M1).
   - A sensor missing at boot that reconnected later would log 0 mW as valid data (M2).
   - Data-link fault codes hid missing-sensor codes (M6).
   - A servo hunting back and forth within one second was not flagged as moving (M7).
   - Wi-Fi stayed on after a failed connection (M4).

   All five were fixed: sampling now runs at about 10 Hz, deliberately out of step with the servo; the sensor is re-initialised when it reappears; the priority was corrected; motion is caught on every loop pass; and the radio goes off after a failure. The buffer moved to PSRAM (8 days, meeting F7). Tests went from 126 to 176 checks, and the end-to-end check now computes its expected energies independently of the code under test (the review called the old version partly circular). This is a concrete example for the Ch 5 AI page: tests written by the same AI that wrote the code missed all five.
7. **AI drafting tools around the group can be wrong in both directions.** ChatGPT's 27 Nov firmware review (shared by AA) was correct about "constrains the current position, not the target". LA's Claude-made test table cited a low-quality blog (scienceguru.blog) as its source for paper diffusing light. Both are useful concrete examples for the Ch 5 AI page.

## Verification

- **By the AI:**
  - both PlatformIO builds (6.9.0 and 8.0.0) succeed with no warnings in the data-link files;
  - host tests 176/176 checks under AddressSanitizer and UBSan;
  - end-to-end PASS: 120 one-minute records stored by the mock ThingSpeak (HTTP 202), completeness 100 %, and energies identical to the 1 Hz input as computed by `analysis/py/ast_metrics.py`;
  - the ThingSpeak certificate issuer was checked against a public certificate record (DigiCert Global G2 TLS RSA SHA256 2020 CA1);
  - an independent agent reviewed the module and found no high, 7 medium and 21 low issues. The fixes were then applied (see item 8 below). The review is summarised in `firmware/integration_chimdi/INTEGRATION.md`.
- **Not yet verified:** anything on the real board: Wi-Fi to a phone hotspot, TLS to ThingSpeak, the INA219 channel mapping, the angle convention, and running from the power bank. These are bench steps D1–D8 (Thu 3 Dec).
- **By AM personally.** Taken from the session record: AM's prompts, his answers to the AI's questions, what he approved, and the messages he sent.
  - Approved the push to `main`, and chose to publish the AI-drafted report sections after the warning that Turnitin can match public text.
  - Approved the three insert-only Notion entries.
  - Turned down the three long WhatsApp drafts, asked for one short message instead, and sent it to the group himself at 06:47.

## Adaptation (AM to complete)

Decisions AM made in the session (recorded by the AI):

- AM approved the push to GitHub, and chose to publish the AI-drafted report sections too, after the Turnitin warning.
- AM approved the insert-only Notion entries.
- AM rejected the three long WhatsApp messages in favour of one short summary for the group.

Still for AM: for each output, say whether you accepted, changed or rejected it, and why. Items to cover:

- the drop-in module vs the full data link;
- the page budget and section split;
- the v3 report sections (rewrite in your own words);
- the evidence pack (the group rewrites it).
