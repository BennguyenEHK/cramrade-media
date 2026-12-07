# Review 2026-W50 (2026-12-06)

Checked: script, shots JSON vs words timings, contact sheet, full-size frames (ffmpeg), screenshots, caption, section 5, "18+".
No video has a study number, a price, "free", teens, a phone app, "AI study plan", "nothing leaves your device", results or first/only claims, or any "18+" text. Every shown feature is live (the how-it-works crops leave out step 2's "phone app" line).
Sources: 01's two URLs (hercampus.com, savemyexams.com) are blocked (curl: proxy 403; WebFetch: host not allowed). I could not open them. 01 cites no number, so this does not block it. 02-05 cite nothing and state no numbers.

| # | Verdict |
|---|---|
| 01 blurting | FIX |
| 02 date-moved | FIX |
| 03 group-answer | PASS |
| 04 mix-topics | PASS |
| 05 notes-where | PASS |

## 01-blurting: FIX

1. The highlight box cuts through "the mitochondria." (shot at t 17.36, `samples/2026-W50/01-blurting.json`):
   `"hl": [26, 196, 218, 230]` -> `"hl": [26, 203, 218, 230]`
2. The hook arrow sits on the "M" of the "FROM MEMORY" label on frame 1, which is the thumbnail:
   `"mark": [107, 140, 10, "arrow"]` -> `"mark": [160, 140, 10, "arrow"]`
3. The caption says more than the video shows. Cramrade does not check a blurt sheet. Replace
   "so the checking step after the blurting method is quick."
   with
   "so you can check every answer against your notes."
   After that, the caption names the keyword "blurting method" twice (once in each paragraph).
   Re-render after edits 1 and 2.

## 02-date-moved: FIX

- On the thumbnail and the first 2.1 s, the hidden scene title "20 DAYS LEFT" shows through the half-see-through hook band. It leaves a ghost "D" and ":" around "IS" in "PLAN IS WRONG".
  Edit shots[0]: `"set": "days_20"` -> `"set": "gaps_shrink"`. This scene has no title, and the amber ring at [254,161] stays on the exam block. Re-render and check frame 1.
- Everything else checks out. The screenshot highlights match the voice: the timeline at 14.40 ("builds the plan from your exam date"), then "Move the date and the whole plan moves with it" at 16.96 ("Change the date"). The spacing description matches section 2.

## 03-group-answer: PASS

The highlights match the voice: "Host a live quiz" at 11.76/"hosts" 13.44, "join by link" at 15.76/"Friends join" 15.76, "whole group's notes" at 17.01/"and the questions" 17.01. The text is readable and the caption matches the video.
Optional: "The person who answers out loud is the one who remembers" is said as fact with no source. It is not a number, so I did not block on it.

## 04-mix-topics: PASS

"Five to seven questions from up to three topics" matches section 2. The highlight on "5 to 7 questions" starts at 18.08, when "five" is spoken. The step-3 crop leaves out the step-2 "phone app" line. No interleaving study numbers are used, which is correct because the scout could not verify Rohrer & Taylor.

## 05-notes-where: PASS

The privacy wording is accurate (note text goes to the server and the AI, files are deleted, it never scans your device or reads your calendar). It does not say "nothing leaves your device". The crops change on the matching words (7.92, 11.96, 14.68, 16.37), and full-size frames are readable.
Optional: the caption's "three answers" checklist is not in the video. It adds to the video but does not contradict it.
