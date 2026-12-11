# AI interaction log — 9 to 11 Dec 2026 (AM, Group 8)

*Privacy note (11 Dec 2026): AM's prompts in this public copy are replaced by one-line summaries, his typed answers are paraphrased, and teammates' chat messages are paraphrased. The unredacted record is available on request.*

Follows [the 5 Dec entry](AI_LOG_ENTRY_2026-12-05.md). The entries written for the 7 Dec and 8 Dec sessions were never pushed to this repository and are not here; 5.5 of the report covers those sessions from the transcripts in Appendix C.

**Tool.** Claude (Anthropic), Claude Opus 5.5, in a claude.ai project thread. It read the group chat (WhatsApp Web), SurreyLearn, Outlook and the shared report (Word for the web) in AM's Chrome through the Claude in Chrome extension. No helper agents were used in these sessions.

**Reference entry (adapt to the report's style).** Anthropic, "Claude" (Opus 5.5), large language model, accessed 11 Dec 2026. [Online]. Available: https://claude.ai

## Prompts (summarised for privacy)

1. 9 Dec: asked for a check of the group chat for anything AM still had to do before the file is sent off, and a short update on the group.
2. 10 Dec: the same request.
3. 11 Dec, 06:47 UTC: the same request, also covering AM's chat with AA and e-mails from the module leader about submission; anything needed to be done at once, in support of the team.
4. 11 Dec, 07:05: asked for the teamwork paragraph to be added to his reflection and for all of AM's parts to be completed.
5. 11 Dec, 07:20: asked to focus only on AM's parts, to check whether the costing was AA's, to fill in "By AM personally" and to finish AM's parts end to end.

Standing rule in force: no message goes to a teammate or anywhere outward-facing until AM has seen the draft.

## What the AI did

- **Read:** the group chat from 8 Dec 09:47 (WhatsApp Web holds nothing earlier), the DM with AA, SurreyLearn's "FINAL PROJECT REPORT" folder (due before 11 Dec 16:01, AM's status "Not Submitted"), and Dr Stolojan's e-mail of 10 Dec 12:46 (every member uploads the report as their own sign-off; each reflection covers the engineering and the teamwork).
- **Wrote:** dated status notes for 9, 10 and 11 Dec with TL;DR bullets and AM's to-do list, kept in the project files and not in this repository.
- **Edited the shared report (11 Dec), in AM's sections only:**
  - 4.3.6 Data Path [AM]: the placeholders became "1 h", "5–10 min" and "Completeness has not yet been measured on the board, let alone over a full day", which matches the section's Verdict (the data link was checked on the PC only); "forwardng" corrected.
  - 5.7, AM's reflection: a teamwork paragraph inserted before "Advice to a group repeating…".
  - Appendix A: entries A.22 (8 Dec), A.23 (9 Dec) and A.24 (10 Dec) added, each marked "Reconstructed on 11 Dec 2026 from the group chat; not a meeting"; the appendix's introduction updated to cover 1 Oct to 10 Dec.
- **Checked, not changed:** Table 5.1 (final costing) sits in the costing section, which AA wrote (with 5.3 and the BOM), so it was left alone. Other members' gaps (E4 mass, a reflection still marked "[Write here]", the "[n]" citations) were reported to AM and not touched.
- **Changed in this repository:** the two open lines in the 5 Dec entry's "By AM personally"; this entry.

## Errors and corrections

- Ctrl+F did not reach Word for the web, so the search text "TBM" and a line break were typed onto the cover page. Undo did not remove them; they were deleted by hand and the cover was compared with the original. After that, searching was done in Viewing mode and edits only in Editing mode.
- A combined key action for a line break, bold and italic merged an Appendix A entry into its heading line. The text was deleted and typed again using the toolbar buttons.
- In A.23 the bold formatting came out on the wrong text (the Discussion text bold, the "Decisions:" label plain). It was reselected and fixed, and checked by zooming in.

## 11 Dec, later: Appendix C redaction and repository clean-up

- **Prompts (summarised).** Asked for the Appendix C transcripts to hide personal details and show a summary of each prompt instead of the prompt itself, and for them to be linked from the report; chose the public GitHub repository to host them. Then asked for the repository to be cleaned of logs, redundant files and anything unredacted, without breaking the report.
- **Did.** Built redacted C1 (66 pages) and C2 (63 pages) in `docs/appendix_c/` and linked them from Appendix C of the shared report. In every AI log entry, replaced AM's verbatim prompts with one-line summaries, paraphrased his typed answers and teammates' chat messages, and added a privacy note. Removed working notes the report does not cite (team status notes, marks playbook, draft minutes, report criteria and plan, AM's report plan, the 25–26 Nov bench runbook and card, research notes and one AI review, a firmware build log) and the Notion link from the hub page; rewrote `START_HERE.md` and `docs/README.md` around the paths the report cites (Appendix G.2, Appendix C). Kept the bench cards of 2–3 Dec, the bench method review and the transmission review, which code comments and `docs/figures/AM_FIGURES.md` cite.
- **Checked.** Every path in Appendix G.2 and Appendix C exists; no relative or repository link in a `.md` or `.html` file is broken; the logs no longer contain AM's prompt wording, the Notion URL or file-system paths.
- **Not changed.** Git history still holds the earlier versions (deleting a file removes it only from the current version).

## By AM personally

- I asked for a check of the group chat, the DM with Abdulmohsin, SurreyLearn and Dr Stolojan's e-mails on 9, 10 and 11 Dec, and for anything needed from me to be done.
- I asked for the teamwork paragraph in my reflection. The AI wrote it from what I did this term (mostly off-site, through the group chat and GitHub), and I asked for it to be put in.
- I told the AI to work only on my sections, to check who owns the costing table instead of editing it, and to fill in these "By AM personally" lines.
- I kept for myself every message to the group and the upload of the final report to SurreyLearn.
