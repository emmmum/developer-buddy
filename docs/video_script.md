# Two-minute backup video: narration and plan

The assignment asks for "a two-minute backup video or screen recording of one complete run". This file holds the text to read, the shot list and the way the video is made. It is a working document for the team (to-do step 8).

**Status on 6 Dec 2026:** a silent draft exists (1:44, recorded on the local copy of the app and labeled "DRAFT" in every frame). The final video still needs two things: the voice recording, and the public address of the app.

## How the video is made

- **Voice.** One teammate reads the narration below and records it on a phone.
- **Picture.** A script opens the app in Google Chrome, moves the mouse pointer, clicks and scrolls, and the screen is recorded. Every click is a real mouse click, and the two live runs in the take are real runs with the AI model. The script types nothing and changes nothing that the page shows: it only scrolls the page and reads its texts.
- **Edit.** The take is one continuous recording, shown in real time. The edit trims its two ends, puts a panel with the current part and the narration text beside the browser, and lays the voice under it. Nothing is cut out and nothing is sped up. The panel says how the video was made.
- **Who did what.** A teammate reads the narration. The narration text, the recording script and the edit were written by the AI coding assistant (Claude Code), which also ran the script and the edit. The team reads the text, changes what it does not agree with, and checks the finished video. The tools are a development aid: they are kept beside this repository on the developer's computer (`developer-buddy-video/`), not in it.

The narration states facts about the two runs: Pip inspected the case before it ran the tests, one of seven tests failed, all three tests passed, no defect was confirmed. The recording script reads these facts from the page during the take. If the page shows something else, that take is not used and a new one is recorded from the start. A take is never patched and never joined to another take.

## The narration

204 words in 11 paragraphs. Keep this text the same as `narration.json` in the video tools.

1. This is Detective Pip, our Developer Buddy. Pip helps a beginner investigate a small classroom Python program.
2. I keep the calculator program and press Run my buddy.
3. The AI model now chooses each action. The app runs the tool and sends back the real result.
4. The activity trace shows each step with Pip's reason and the real tool result. Pip inspected the case first, and then ran the supplied tests.
5. The case report has four parts. One of seven supplied tests failed: seven divided by two gave three, not three point five. Observed marks what the tests showed. Suggestion marks an idea that nobody has tested yet. The last line shows the limits: five model calls and four tool runs.
6. Next, the task counter program. Choosing it clears the old result.
7. While Pip works, the status box shows each step. Only the bundled classroom code is run.
8. Here all three supplied tests pass. No defect is confirmed, and Pip still names one limitation.
9. Pressing Run again gives a cached copy, with no new model call. Reset clears the result and the cached copies.
10. Replay a saved run shows an earlier investigation, clearly labeled as a replay, not a fresh run.
11. Thank you for watching.

## How to record the voice

- Use the voice recorder of a phone, in a quiet room, with the phone about 20 cm from your mouth. Put the phone down so that your hand does not rub on it.
- Make **one recording** of all eleven paragraphs, in order.
- **Stay silent for two to three seconds between two paragraphs.** The pauses are how the paragraphs are found, and they are cut out afterwards. Inside a paragraph, do not stop for longer than a second.
- After a slip, stay silent for two seconds and read that paragraph again from its beginning. Do not stop the recording. The bad attempt is left out afterwards.
- Read at a calm pace. The speech alone should take about 1 min 35 s and not more than 1 min 45 s. With the pauses, the whole recording lasts about two minutes.
- Send the file as the phone saved it (m4a, mp3 or wav). It needs no editing.

The take is recorded after the voice, because the pointer follows the real length of each paragraph.

## Shot list

The times are from the silent draft, which was paced by an estimate of 135 words a minute. The final take follows the real voice, so its times will differ by a few seconds.

| From | Part | On the screen | Paragraphs |
|---|---|---|---|
| 0:00 | 1 · The app | The address, the title and the two-sentence description. | 1 |
| 0:09 | 2 · Live run 1 · calculator | The program list stays on `calculator`. **Run my buddy** is pressed. The status box lists each step while the model works (9.9 s in the draft). | 2, 3 |
| 0:23 | 3 · Activity trace | The label "Live run". Step 1 with Pip's reason and the tool result, then step 2. | 4 |
| 0:35 | 4 · Case report | The four parts. "1 of 7 supplied tests failed (6 passed)." The excerpt with `assert 3 == 3.5`. The badges "Observed" and "Suggestion". The last line: "Model calls: 3 of 5 · Tool runs: 2 of 4". | 5 |
| 0:59 | 5 · Live run 2 · task_counter | `task_counter` is chosen and the old result disappears. **Run my buddy**, the status box, then "All 3 supplied tests passed.", "no defect confirmed" and "One limitation". | 6, 7, 8 |
| 1:24 | 6 · Cached copy · Reset | **Run my buddy** again: "Cached copy … no new model call was made." **Reset**: the clean page. | 9 |
| 1:34 | 7 · Replay of a saved run | **Replay a saved run**: the label "REPLAY of a saved run · … · not a fresh run". | 10, 11 |
| 1:44 | End | | |

## Before the video is handed in

- [x] The take was recorded on the public `streamlit.app` address, after the classmate's change (to-do step 7), and the address is readable in the picture. (7 Dec 2026, `developer-pip.streamlit.app`)
- [x] The video is not longer than two minutes. (1:50)
- [ ] The Secrets page and the key are not in the picture.
- [ ] The labels are readable: "Live run", "Cached copy" and "REPLAY of a saved run · … · not a fresh run".
- [ ] The report says who read the narration and how the video was made (to-do step 11).
- [ ] The video is handed in together with the public address. The assignment says that neither the video nor the saved replay replaces the public app.

## If you record the screen yourself instead

Follow the shot list in a private browser window on the public address. On Ubuntu 22.04, `Ctrl+Shift+Alt+R` starts and stops the built-in screen recorder. It saves a WebM file without sound in `~/Videos/Screencasts`. Record the voice separately as described above. The two files can then be joined and trimmed to two minutes.
