# Team to-do before submitting

Everything in this repository was built and checked on a developer's computer on 6 Dec 2026. The steps below still need a person: an account, a browser, a classmate or a decision. Tick each box when it is done. This file is the team's working list and is not part of the submission.

Most of the code and the first drafts of the documents were written with an AI coding assistant. Steps 9 to 11 are where the team reads those drafts, checks them and makes them its own.

## A · Before deploying

- [ ] **1. Canvas.** Both teammates join the same group for this assignment in Canvas.
- [ ] **2. GitHub.** The repository is <https://github.com/emmmum/developer-buddy>. It is private. The teammate was invited as a collaborator on 6 Dec 2026 and accepts the invitation at <https://github.com/emmmum/developer-buddy/invitations>, then clones the repository. An invitation that is not accepted expires after seven days. The owner can send a new one under **Settings → Collaborators**. The teammate does not need the API key: the checks (`python -m pytest checks`) and the replays work without one, and live runs can be tried on the public app.
- [x] **3. The model.** Decided on 7 Dec 2026: the team keeps the Anthropic Claude API with the key it already had, and does not ask the instructor first. The assignment says "No need to buy a subscription for this project", and its paragraph on Gemini says "do not enable paid billing for this assignment". A live run costs about 4 US cents (measured on 6 Dec 2026). If the instructor objects later, the model integration is one file, `model_client.py`, and the saved runs, the screenshots and the check records would have to be made again with the new model.

## B · Deploy

- [ ] **4. Deploy on Streamlit Community Cloud.** Follow "Deploying on Streamlit Community Cloud" in the [README](../README.md). Only someone with admin rights on the repository can deploy it. On a personal repository that is its owner. The key goes into the app's **Secrets** and nowhere else.
  - The repository is private, so Streamlit first needs access to private repositories (README step 3).
  - After deploying, choose "This app is public and searchable" under **Settings → Sharing** (README step 7). An app from a private repository starts out private, and the instructor could not open it.
  - Streamlit allows one private app at a time. If it refuses to deploy for that reason, make the other private app public or delete it.
- [ ] **5. First look, signed out.** Open the address in a private browser window.
  - Leave the program on `calculator` and press **Run my buddy**. The report must say "1 of 7 supplied tests failed (6 passed)."
  - Choose `task_counter` and press **Run my buddy**. The report must say "All 3 supplied tests passed."
  - Press **Reset**, then run once more.
  - Open **Replay a saved run** and look at one replay.

  Whether the test tool starts on the platform could not be tried before deployment, so this is the first thing to look at. If a report is tagged "Tests did not run · nothing confirmed", the tests could not start there. Stop and fix that first.

## C · Check the public app

- [ ] **6. Repeat the five scenario checks by hand.** The steps and the expected texts are in [`scenario_checks.md`](scenario_checks.md). This takes about 15 minutes and about ten live runs. Then fill in the block "Status on the public app" in that file.
  - Parts 3b, 3c and 3d were first run from the command line and then replayed. This time, type each request into the request box.
  - If the page says "Live runs are paused", this browser session has used its 10 live runs. Reload the page to go on.
  - Record 5: only part 5a can be repeated on the public app. Remove the key under **Settings → Secrets**, wait about a minute and run once. The page must say "Pip's AI model is not connected" and offer the replay. **Then put the key back and run once more to see a live run.** The assignment says: "Restore the live configuration before submission."
- [ ] **7. Classmate try-out.** Give one classmate (not your teammate) the address and nothing else. Ask them to open it in a private window, to use the app without help, and to say what confused them. This is also the repeat of the signed-out check that the assignment asks for. Write down one confusing part. Make one change that answers it, usually a text or a label in `app.py`. Run `python -m pytest checks`, because a check that compares page texts may need the new wording. Push, and look at the public app again.
- [ ] **8. Two-minute video.** The narration, the shot list and the way the video is made are in [`video_script.md`](video_script.md).
  - Done on 6 Dec 2026: a silent draft, 1:44 long, recorded on the local copy of the app and labeled "DRAFT". It is on the developer's computer, not in the repository.
  - Done on 7 Dec 2026: Yifan recorded the narration on a phone, paragraph by paragraph. It read 115.7 s, so the edit plays the voice 5 % faster at the same pitch (110.2 s). A voiced draft on the local app is 1:59.5 long and still labeled "DRAFT". Say in the report that the voice was sped up by 5 %.
  - Still needed: the app's public address (step 4). The voiced draft has only half a second to spare, so the final take may need to leave out the second run, or the slowest paragraphs (1, 4, 8 and 10) read again a little faster.
  - The final take is recorded on the public app after step 7, so that it shows the final app. Keep the Secrets page and the key out of the picture.
  - Read the narration before recording it and change what you do not agree with. Then go through the list "Before the video is handed in" in that file.

## D · Read, check and finish the documents

- [ ] **9. The notes on the six saved runs.** The replay page shows a "Developers' note, added after reading this run" for each saved run. The six notes were drafted with the AI assistant. Open each replay, read the run and then its note, and keep, reword or shorten the note. The texts are `saved.title` and `saved.note` at the end of each file in `saved_runs/`. Change nothing else in those files: the rest is the record of a real run.
- [ ] **10. The hand-checks.** Repeat the nine rows of "How to repeat the hand-checks" at the end of [`scenario_checks.md`](scenario_checks.md). It takes about five minutes. The sections "Check of Pip's suggestion against the requirements" in that file rest on these results, so read them too and change what you do not agree with.
- [ ] **11. The report.** In [`report.md`](report.md):
  - Fill in the blanks: the public URL, the backup video, the team members and their contributions, the classmate's feedback and your change, and the line "Repeated by hand on the public app".
  - The repository link carries the note "private for now". Before handing in, replace the note with what is true then: remove it if the repository is public, or write "private, ZIP attached" (see step 13).
  - Three items are marked DRAFT: the sentence about the AI coding assistant, "One thing your buddy does well" and "One thing you would not trust it to decide". Rewrite them in your own words or confirm them, then remove the marks.
  - Say truthfully who did what, including the use of the AI coding assistant and how the video was made (see [`video_script.md`](video_script.md)). Check the course's policy on AI tools first, or ask the instructor.
  - The six boxes under "Submission check" are empty on purpose. Tick each one only after you have seen it yourself on the public app. Checked so far, on a developer's computer on 6 Dec 2026: both required cases work through the tool loop, the replay is labeled, and no file in the repository contains a key.
  - The limit is three pages. At 11 pt with one-inch margins the draft is about 2¾ pages, so check the length again after filling in the blanks. If it runs over, shorten check record 3 or the trace first. The full versions are in `scenario_checks.md`.
- [ ] **12. The README.** Put the public address under "Try it".

## E · Submit

- [ ] **13. Hand in.**
  - First line: the public `https://….streamlit.app` address (not a GitHub or localhost address) and one sentence on what to click. For example: "Press Run my buddy, then choose task_counter and press it again."
  - The source code. The repository is private, so choose one of these:
    - Make it public shortly before handing in: on GitHub, **Settings → General → Danger Zone → Change repository visibility**. Then the link is enough. The commit history becomes public too, with the authors' e-mail addresses.
    - Keep it private and attach a ZIP. Make it with `git archive --format=zip --prefix=developer-buddy/ --output ../developer-buddy.zip HEAD`, or with **Code → Download ZIP** on GitHub. Do not zip the project folder by hand: it contains `.streamlit/secrets.toml` with the real key.
  - The report as a PDF, three pages at most.
  - The video.
  - No key anywhere: not in the files, the screenshots, the video or the text of the submission.

## F · Until grading is over

- [ ] **14. Keep the app up** through grading and for at least seven days after the due date, or until the instructor says that grading is complete. An app that has had no visitors for 12 hours goes to sleep, and the next visitor has to press a wake-up button. Open the app shortly before the due date and now and then afterwards. Every push to `main` updates the public app, so run `python -m pytest checks` before pushing.
- [ ] **15. Look after the key.**
  - The key **expires on 5 Jan 2027**. After that, every live run ends with "The AI service did not accept this app's key". If grading can last longer than that, make a new key in the Anthropic Console before that date and paste it into the app's Secrets.
  - Set a spend limit in the Anthropic Console. The app's own limit is 100 live runs a day for all visitors together, which is about 4 US dollars, and the count starts again whenever the app restarts.
  - When grading is over, delete the key in the Console.
