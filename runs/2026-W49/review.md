# Review, 2026-W49 (2026-11-29)

| # | video | verdict |
|---|---|---|
| 01 | reread-finals | PASS (the sources could not be opened, see below) |
| 02 | three-finals | FIX |
| 03 | finals-group | FIX |
| 04 | ten-days | PASS (the sources could not be opened; check one plan detail) |
| 05 | quote-check | PASS |

## Checks run on all five

- **Sources:** I could not open any cited URL from this session. curl got a 403 from the proxy, and WebFetch returned `ENOTFOUND` (host not in the allowed network domains) for source.washu.edu, www.psychologicalscience.org, pubmed.ncbi.nlm.nih.gov and www.evullab.org. These are the same URLs the W44 queue used for the same numbers. The numbers below match the W44 copy Minh approved and the papers as I know them, but no page was opened this week, so the content-plan rule ("2 sources you opened") is not met again this week. Allow these four hosts and re-check before posting 01 and 04.
- **"18+":** `engine/scan_text.py videos/2026-W49 engine/assets/screens` scanned 16 files and found 0 with forbidden text. None of the scripts, captions or titles contains "18+" or "18 and over".
- **Section 5:** none of the five mentions teens, a phone app, alarms, prices, "free", "AI study plan", "nothing leaves your device", results, or first/only claims. All five CTAs point to the waitlist.
- **Voice tags:** `[excited]` is in the words files, but the engine drops it from the captions (`notch_v2.py:781`).
- **Readability:** I pulled full-size 1080x1920 frames of the screenshot shots in 01, 02, 03 and 05. The text reads on a phone. The smallest is "From your notes, line 14" on `plan-card.png`, at about 25 px and dim. It is still legible, but don't make it any smaller.

## 01 reread-finals: PASS

- **Numbers:** 40% vs 61% one week later, Roediger & Karpicke 2006. This is the repeated-study vs repeated-test result: study 4 times gave 40%, study once then test 3 times gave 61%. "Re-read" vs "tested themselves" is a fair plain-words version. Same claim and same two sources as W44. It is not re-verified this week (see above).
- **Repeat rule:** the hook is new, and the last post of this number was W44 on 2026-10-30, more than 4 weeks ago.
- **Screenshots:** `question-source.png` plays on "Cramrade writes questions from your own notes", and `plan-card.png` plays on "each one shows the line it came from", with the box on "From your notes, line 14". Both match the voice.
- **Caption:** agrees with the video.

## 02 three-finals: FIX

1. **The screenshot does not match the voice.** From 13.52 to 17.24 s, `plan-card.png` (one Biology exam, box on the Exam day cube) is on screen while the voice says "closer, bigger exams first". No screenshot shows several exams being ranked. In `samples/2026-W49/02-three-finals.json`:
   - keep the `screen` shot at `t: 13.52` (it plays on "Cramrade plans it that way");
   - insert `{"t": 15.28, "set": "three_exams", "cam": {"z": [1.0, 1.08], "c": [135, 200]}}` before the `t: 17.24` `mock_day` shot.

   That way the claim about several exams plays over the drawn scene, not over a single-exam screenshot.
2. **A product claim goes beyond docs/knowledge.md.** The voice says "The day before, only review what you missed", then "Cramrade plans it that way: ... a final review the day before". Together these imply that Cramrade's final review covers only missed questions, and knowledge.md only says "a final review the day before". Either confirm in the plan code that the final review targets missed questions, or re-voice the line as "Cramrade plans the dates for you:" (re-run the voice and words, then re-render).
3. **Note (not blocking):** there is no study or number, so this video departs from the "Notch explains" formula. The queue note explains why.

## 03 finals-group: FIX

1. **The screenshot does not match the voice.** `podium.png` (the end-of-quiz podium) appears at 18.16 s, on "Friends join with a code or a link". Joining is not on that screen. In `samples/2026-W49/03-finals-group.json`:
   - insert a shot at `t: 18.16`: `{"set": "screen", "cam": {"z": [1, 1], "c": [135, 200]}, "screen": {"file": "home/how-it-works.png", "crop": [702, 0, 953, 274], "hl": [38, 135, 235, 185]}}`. The box goes on "Classmates join by link, on any device".
   - change the podium shot's `t` from `18.16` to `20.2`, so it starts on "the scores update live".

   Re-render afterwards and check that the new box sits on the "Classmates" bullet.
2. **Everything else is fine.** The step-4 crop on "Host a live quiz in the browser" matches "one person hosts a live quiz". "From the group's own notes" matches the site copy. The podium names are sample data. The caption agrees with the video.

## 04 ten-days: PASS

- **Numbers:** "more than 1,350 people" (Cepeda et al. 2008 had 1,354 participants). "The best gap was a fraction of the time left" is true to the paper: the best gap shrinks as a share of the test delay, from about 20-40% for short delays to about 5-10% at a year. The same claim and sources were used in W44. Not opened this week (see above).
- **Product:** "about a fifth of the days left" and "every day in the final week" match knowledge.md.
- **Confirm before posting:** the last timeline frame fills today, +2, then every day from +4 (6 days left) up to the exam. Day +3 (7 days left) is empty. If the plan code counts 7 days left as the final week, add a review on that day: either fill the 4th block of `gaps_10`, or change "then two more" to "then once more". If the code skips that day, leave it.
- **Note (not blocking):** "1/5 = NEXT GAP" is on screen from 7.92 s, while the voice is still describing the study. A fifth falls inside the study's range, so it is not wrong.
- **Screenshot:** `home/date-not-streak.png`, with the box on "Sessions get closer together as the day nears", matches "Cramrade spaces them". The caption agrees with the video.

## 05 quote-check: PASS

- **Numbers:** there are none.
- **Claims:** quote check, word-for-word check, and "dropped, not patched" are all in knowledge.md section 2. "Your notes, and only your notes" is site copy. The line about chatbots is general, not a first/only claim about a competitor.
- **Screenshots:** `question-source.png` plays on "writes questions only from your notes", `plan-card.png` on "Every question quotes...", `quote-check-card.png` with the box on "Kept" on "checks that quote word for word", then with the box on "Dropped" on "If it isn't there". All match the voice and are legible at full size.
- **Note (not blocking):** `#practicequestions` is not in the content plan's hashtag list. If you want to follow the list exactly, swap it for `#studyhacks`. The cost is that the keyword is then no longer one of the hashtags.

## Round 2 (02 and 03 re-rendered, 2026-11-29)

| # | video | verdict |
|---|---|---|
| 01 | reread-finals | PASS (unchanged; the sources still could not be opened) |
| 02 | three-finals | PASS |
| 03 | finals-group | PASS |
| 04 | ten-days | PASS |
| 05 | quote-check | PASS (unchanged) |

- **02:** the `three_exams` shot (BIO / CHEM / HIST) now starts at 15.28, on "closer, bigger exams first". The Biology screenshot stays only on "Cramrade plans it that way". I checked frames at 14.5, 16 and 17.5 s. On the voice point: I accept the coordinator's reading. The app part of the line lists only "a final review the day before", and caption paragraph 2 matches it, so no re-voice is needed.
- **03:** from 18.16, the step-4 crop has its box on "Classmates join by link, on any device", on "Friends join with a code or a link". The podium starts at 20.08, on "and the scores update live". I checked frames at 18.8, 19.9 and 20.6 s. The box sits on the right line.
- **04:** `review_days(10)` in `engine/v2/notch_v2.py` returns days 0, 2, 4, 5, 6, 7, 8, 9. The step only becomes daily once 7 or fewer days are left, and a 2-day step from day 2 lands on day 4. So the empty block on day 3 is what that rule gives, and "then two more" is correct. Its docstring says it is the same rule as the app, but I have not seen the app code itself.
- **"18+":** a re-scan of the new 02 and 03 renders with `engine/scan_text.py` found nothing.
- **Still open:** the four source hosts are blocked. Open them and check the numbers in 01 and 04 before those post.
