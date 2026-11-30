# Draft minutes for 25/11 and 26/11 (for LA to check and paste into Notion)

30 Nov 2026 · AM, drafted with AI from the group chat. Notion has no minutes after 19/11, but Appendix A must contain **all** weekly meeting summaries. Every line below comes from the chat; anything we could not confirm is marked *(confirm)*. Edit freely: the minutes are LA's.

## 25/11/2026: build session, EARS makerspace, about 15:00–18:00

**Present:** LA, CO, CH. *(Confirm: AA said he was busy; AO and AM are not mentioned as present.)*

**Notes**

- CH brought the 3D-printed tracker parts. Some broke during printing and modified parts were reprinted that evening (20:04).
- CO had most of the modules; the solar panels and photodiodes were still to be fitted (12:57).
- The prototype was assembled, wired and coded. By the evening CO reported that everything works and only the sensors need tweaking (20:32, 21:14).

**Actions**

- AA: focus on the PCB at the Thursday lab (CO's suggestion).
- AA: bring his own ESP32 as a spare board.
- CH: reprint the modified parts.

## 26/11/2026: weekly lab, 10:00–13:00

**Present:** AA (from 10:00), LA (late), CH (from about 11:15), CO (from about 13:00). *(Confirm AM.)* **Absent:** AO (phone broken).

**Notes**

- CO shared his tracker firmware (GitHub: Chimdi-O/Sun-Tracking-Solar-Panel, PlatformIO in VS Code).
- **Agreed test method.** The lamp moves on an arc of radius about 1.2 m centred on the panel pivot, in 15° steps (1 step = 1 "hour") from −90° to +90°. The tracker limits are ±45°. The lamp is set at discrete positions; this is not a continuous sweep. CO confirmed.
- **Test cases** (multiple runs, averaged):
  - A: ideal (clear);
  - B: diffuse light (paper over the lamp);
  - C: winter solstice (lamp offset);
  - D: summer solstice (lamp offset, angles from Guildford's latitude).
- Data recording: LA asked whether the data points are sent through `transmission.cpp` or recorded by hand. Still open; answered 30/11, since AM's data link now fits CO's firmware.
- AA started the PCB (progress on Notion > TESTING PHASE > PCB Design). He needs CO's final solar-sensing circuit.
- CH finished the solar-panel mount (14:17) and the servo part (18:01).
- LA: not much testing was possible in the lab. LA will start the report's opening sections plus the Gantt and SMART objectives.

**Actions**

- CO: send AA the final solar-sensing circuit.
- CO: finish the firmware. ("Apart from transmission the code is 90 % done", 20:54.)
- LA: start the report's opening sections, Gantt and SMART objectives.
- AA: PCB progress on Notion.
- CH: an inclinometer mount for the panel (CO's request, 27/11).

## Also worth minuting (decisions in the chat, 27/11)

- The servo cannot hold the panel steadily: it shakes (CO's video).
- Options discussed: a 15 kg·cm metal-gear servo (CO), against no budget left because PCBs still need ordering (AA). CO proposed splitting the cost.
- AA's ChatGPT review of the firmware: it flagged that the code constrains the current position instead of the target and has no deadband, and thought the shaking was probably mechanical or power-related.
- **Decision still needed:** a stronger servo or balancing the panel; whether to order the PCB.
