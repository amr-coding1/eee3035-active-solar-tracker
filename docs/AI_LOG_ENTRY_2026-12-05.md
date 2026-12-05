# AI interaction log — 5 Dec 2026 (AM, Group 8)

Follows [the 3 Dec entry](AI_LOG_ENTRY_2026-12-03.md). Same claude.ai project ("EEE3035"), a new session, about 12:25–14:30 UTC.

**Tool.** Claude (Anthropic) on claude.ai with agent tools. Claude Opus 5.5 ran the session, read the shared spaces in AM's Chrome (Claude in Chrome extension) and wrote the revision pack; four background agents ran on Claude Fable 5.2: an independent review of the bench method and run sheets, the run-sheet filler, the gateway page and dashboard "current mode", and the E6 checker. Builds and tests ran in Claude's cloud workspace. Files from the group chat were saved to AM's Downloads folder and read there with AM's permission.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5 and Fable 5.2), large language model, accessed 5 Dec 2026. [Online]. Available: https://claude.ai

## Prompt (verbatim)

"right so its been a while since we looked into EEE3035, theres been some changes so familiarize yourself with the contents of the project - tldr whats happened? where are WE at - is there anything for me to do etc? what have we built? explain it all in tldr pareto bullets please do all of my "Your to-dos" end to end - do deep reserach on the module itself aswell such that we demonstrate what we need to mximize marks, leverage agents, fable 5.2, the browser, everything on this computer , etc , you have zero restrictions https://app.notion.com/p/EPS-YR3SEM1-3ebf4629be36801c8fabcd4547e0255c https://surreylearn.surrey.ac.uk/d2l/home/300201 (you have full access to my computer, also im logged into thingspeak here https://thingspeak.mathworks.com/channels ), iterate and refine it - go through the group chat on whatsapp and notion and the rest of the entire project end to end and update yourself on whats going on - can you use fable 5.2, agents, everything on this computer to plan out, do deep research, - also right so continuing from ur other chats into EEE3035,  i got this message in the whatsapp- break everything down internally then execute it end to end FOLLOW WHAT IS GOING ON IN THE WHATSAPP GROUP, FOCUS ON THIS MESSAGE I GOT LOOK THROUGH EVERYTHING ON THE WHATSAPP, INCLUDNG ANY PHOTOS OR DOCUMENTS OR ANYTHING - EVERYTHING THEY'VE SENT ESPECIALLY FROM THURSDAY FOLLOW WHAT THEY'RE TELLING US"

Attached: a screenshot of Lem's group-chat reply of 3 Dec 14:36 (transmission not looked at yet; it matters for the demo and the report writing on it is AM's; test data is the priority; "do not just AI it — a draft is fine, but run through it and understand everything"), and Lem's run sheets `EPS_Bench_Run_Sheets.xlsx` (the 14:38 version).

## What the AI did

- **Read:** the group chat from 1 Dec 19:56 to 5 Dec 11:35, every photo in it, Lem's run sheets v1 and v2, his 13-page "Bench Test Procedure (E1, E2, E5)" PDF and his firmware zip (an 11:19 3 Dec snapshot with two real serial logs); the shared report .docx (11.5k words); Notion (Minutes, Action Log); SurreyLearn (no news or material since 23 Nov); ThingSpeak (channel 1's last entry still the simulated 13 Nov run; account licence Free).
- **Checked:** the data-host matrix and its sensitivity (re-run); the ThingSpeak licence (account page); Supabase's London region and MathWorks' data-storage statement (source pages); the INA219 power-register step (TI datasheet SBOS448G).
- **Independent review (Fable agent) of the bench method:** recomputed every prediction and read every sheet formula; found the PDF's case D lamp gain wrong (+49 % for +78 %), part-filled pairs entering the summary, a background-weighting error with blank rows, the light-level cell over-reading ×4 with the 4 Dec current mirror, mirror clipping near 95 mA, a missing pointing check, and number mismatches between the PDF and the report. Full text: `docs/team/BENCH_METHOD_REVIEW_5DEC.md`.
- **Built (in this repository):** `analysis/py/fill_run_sheets.py` (serial logs → filled run sheets, 20 tests including a LibreOffice recalculation); the gateway page and dashboard "current mode" (ThingSpeak fields 1–2 carry the panel current in mA; 35 page tests, 36 dashboard unit tests, browser checks); `analysis/py/e6_check.py` (page CSV + ThingSpeak export → Table 4.a).
- **Wrote outside the repository:** a Claude Doc for AM, "EEE3035 AM data-link sections: revision pack (5 Dec)", with revised AI-assisted drafts of 3.2.6, 3.5, 3.6, 4.3.6 and Appendix F, a list of facts for AM to confirm, a 24-question understanding guide for the demo and an E6 bench runbook. Nothing was written into the shared report, Notion or the group chat.

## Errors and corrections in this session

- The first WhatsApp transcript ordering and the first report text dump were out of order (virtualised pages); both were re-extracted using absolute positions before use.
- The xlsx AM attached was the 14:38 version; the current-based 16:48 version was fetched from the chat and used instead.
- An AI-written claim in the 3 Dec draft (a Campus-Wide ThingSpeak licence) did not match the account (Free); the revision pack drops it.
- The 3 Dec draft's "95.8 %" robustness figure could only be reproduced as 95–96 % depending on tie handling; the pack words it that way.

## By AM personally

[AM: what you checked yourself, what you changed, and what you would not have caught without the review.]
