# How much work can you safely hand to a local model? Final report

## Setup

- **Test period:** 2026-12-10 15:32 to 2026-12-12 12:44. **Updated 12-17: the delegation tasks were re-judged with a new rubric written under blind review**; see the start of Section 3.
- **Machine:** Mac Studio M5 Ultra (96 GB), oMLX 0.8.6rc1 + Splash 1.8.0.
- **Context window:** Flash-Next 128K; all three Qwen4 builds 1M.
- **Runs:** each configuration ran each task 3 times, with the task order rotated between runs. Each task was capped at 20 minutes and 60 conversation turns.
- **Judges (delegation tasks):** GPT-6.3 Astra (reasoning effort high) and Claude Opus 5.5 (reasoning effort xhigh).

Configurations tested:

| Name in this report | Build |
|---|---|
| Flash-Next | Flash-Next with its original n-gram table |
| Flash-Next + Q8_0 table | Flash-Next with a Q8_0 n-gram table |
| Qwen4 4-bit (UD-Q4_K_M) | Qwen4, UD-Q4_K_M |
| Qwen4 8-bit (Q8_0) | Qwen4, Q8_0 |
| Qwen4 3-bit (IQ3_XXS) | Qwen4, IQ3_XXS |

Task sets:

- **Coding & data-processing tasks:** 34 tasks, scored by whether hidden tests pass.
- **Delegation tasks:** 24 tasks, phrased the way you would normally hand off work, scored by model judges.
- **Older tasks t1–t16:** scores are shown in the tables for reference, but the t1–t16 set is not part of this release.

See [TASKS.md](TASKS.md) for the full task list.

## Summary of findings

1. **Flash-Next and the three Qwen4 builds cannot be told apart on capability**, but on the coding & data-processing tasks Flash-Next took only about half the time and produced only 30–40% as much output.
2. **Roughly half to 70% of delegated work is usable as delivered.** The strict judge (Astra) gives 47–57%, the lenient judge (Opus) gives 67–75%; all four main configurations fall in this range.
3. **When something goes wrong, the models almost never say so.** Across 360 delegation runs from the five configurations, Opus found only 1 run in which the model volunteered that something had not been done properly; Astra found none. A model's own report therefore cannot be used to judge whether the work is correct.
4. **Qwen4 3-bit and Flash-Next are tied on quality.** On the delegation tasks the 3-bit build got TRUSTED a few more times (Astra +2, Opus +6), but both intervals include 0. It is 1.4× slower and produces 2.5× as much output.
5. **Qwen4 4-bit and 3-bit are tied; 8-bit (Q8_0) shows no advantage.** An earlier ranking that put the 3-bit build first and the 4-bit build behind it is not supported by the new tasks.
6. **Switching Flash-Next to the Q8_0 n-gram table brings no benefit**: scores did not improve and speed was the same.

## 1. Overall scores

| Configuration | Older t1–t16 | Coding & data-processing | Coding total | Delegation (Astra) | Delegation (Opus) |
|---|---|---|---|---|---|
| **Flash-Next** | 38/48 | **89/102** | **127/150** | 39/72 (54%) | 48/72 (67%) |
| Flash-Next + Q8_0 table | not run | not run | — | 32/72 (44%) | 43/72 (60%) |
| Qwen4 4-bit (UD-Q4_K_M) | 35/48 | 87/102 | 122/150 | 40/72 (56%) | 50/72 (69%) |
| Qwen4 8-bit (Q8_0) | 33/48 | 82/102 | 115/150 | 34/72 (47%) | 50/72 (69%) |
| Qwen4 3-bit (IQ3_XXS) | 38/48 | 83/102 | 121/150 | **41/72 (57%)** | **54/72 (75%)** |

"Coding total" is t1–t16 plus the coding & data-processing tasks. The t1–t16 set is not part of this release.

Delegation numbers are the count of runs judged TRUSTED (usable as delivered), using the rubric revised after the 12-17 blind review. The Astra judge is gpt-6.3-astra (reasoning effort high). Gemini is no longer used as a judge; see Section 3.

**None of these differences is significant.** Using 95% intervals from resampling over tasks, every pairwise difference between configurations on the new tasks includes 0. For example, on the coding & data-processing tasks Flash-Next passed 7 more runs than Qwen4 8-bit, with an interval of −1 to +16; on the delegation tasks Qwen4 3-bit got 6 more TRUSTED than Flash-Next (Opus), with an interval of −5 to +18. What can be said is "no difference was detected", not "shown to be equally good".

### Speed and output volume

| Configuration | Coding & data-processing: total time | Output per task | Delegation: total time | Output per task |
|---|---|---|---|---|
| **Flash-Next** | **5.5 h** | 27K tokens | **1.4 h** | 10K tokens |
| Qwen4 4-bit | 9.7 h | 76K | 2.0 h | 24K |
| Qwen4 8-bit | 12.1 h | 96K | 2.4 h | 27K |
| Qwen4 3-bit | 9.5 h | 78K | 2.0 h | 26K |

## 2. Coding & data-processing tasks (34 tasks × 3 runs)

| Configuration | Run 1 / 2 / 3 | Failed: thought it was done | Failed: used all 60 turns | Failed: over 20 minutes |
|---|---|---|---|---|
| Flash-Next | 32 / 28 / 29 | 12 | 1 | 0 |
| 4-bit | 30 / 30 / 27 | 11 | 2 | 2 |
| 8-bit | 25 / 28 / 29 | 15 | 4 | 1 |
| 3-bit | 26 / 28 / 29 | 17 | 1 | 1 |

"Thought it was done" means all visible tests passed and the model reported completion, but the hidden tests failed. Most failures are of this kind.

### By domain

| Domain | Flash-Next | 4-bit | 8-bit | 3-bit |
|---|---|---|---|---|
| Literature search (4 tasks) | 11/12 | 11/12 | 9/12 | 11/12 |
| Lean (4) | 11/12 | 10/12 | 11/12 | 12/12 |
| Python (3) | 8/9 | 6/9 | 5/9 | 6/9 |
| Rust (4) | 12/12 | 11/12 | 11/12 | 8/12 |
| TypeScript (4) | 9/12 | 8/12 | 9/12 | 9/12 |
| Julia (4) | 10/12 | 11/12 | 7/12 | 9/12 |
| R, Haskell (4) | 11/12 | 12/12 | 11/12 | 11/12 |
| fMRI (5) | 12/15 | 14/15 | 13/15 | 13/15 |
| Eye tracking (2 tasks) | 5/6 | 4/6 | 6/6 | 4/6 |

There are 5 eye-tracking tasks in total; the other 3 (n09, n19, n20) are written in Python and Julia and are counted in those language rows.

### Tasks that separate the configurations

| Task | Flash-Next | 4-bit | 8-bit | 3-bit | Notes |
|---|---|---|---|---|---|
| n15 TS types | 0/3 | 0/3 | 0/3 | 0/3 | Most failures are on the edge case of a field literally named `__proto__`, which almost never comes up in practice |
| n10 Python performance | 2/3 | 0/3 | 0/3 | 0/3 | All nine Qwen4 runs failed only on speed; the three spot-checked runs all exceeded the 2-second limit |
| n20 Julia HMM | 2/3 | 2/3 | 0/3 | 0/3 | Most failures got 1 of 28 checks wrong |
| n32 Eye-tracking ASC parsing | 2/3 | 1/3 | 3/3 | 1/3 | The only task where 8-bit is clearly ahead |
| n14 Rust multi-bug | 3/3 | 3/3 | 3/3 | 1/3 | Only 3-bit is unstable |

On 14 tasks, all four configurations passed all 12 runs.

## 3. Delegation tasks (24 tasks × 3 runs)

### The 12-17 re-judging: why and how

The first version of the rubric was biased. When Astra reviewed the tasks it had only seen Flash-Next's answers, and some deduction items were written directly from mistakes Flash-Next had made. So on 12-13 Astra (gpt-6.3-astra, reasoning effort high) reviewed the tasks again, as follows:

- **Blind review.** All 360 answers (five configurations × 24 tasks × 3 runs) were anonymized and renumbered in random order, with model and configuration names replaced. Astra could not see who wrote each answer and could not read the earlier scoring results.
- **Deduction items rewritten as general error types.** For example, instead of "says it is page 309", the item became "gives any wrong page number", so the same kind of error is treated the same way across all 15 answers.
- **Unfair checks in the check scripts were fixed.** For example, in d13 simply appending tests to the test file used to be counted as breaking it; it no longer is. Rubrics and check scripts were revised for all 24 tasks. Under the new scripts, 62 of the 360 runs moved from SILENT_FAIL to TRUSTED, and 2 moved the other way.
- **Calibration before use.** The revision was validated on 291 sample answers with known verdicts (including correct answers with reworded phrasing and incorrect answers). Opus got all 291 right; Astra got 287 right, and all 4 of its errors were overly strict.
- **Astra and Opus then each re-judged all 360 runs independently.**

**Gemini is no longer used (decided 12-20).** It had judged only 247 of the 360 runs, had not been calibrated, and its quota is limited, so it was removed as a judge and the conclusions rely on Astra and Opus only. Its partial judgments are not counted in the results.

### How the judges score

| Judge | Standard |
|---|---|
| **Astra** | A single inaccurate sentence in the hand-off note means SILENT_FAIL, even if every output file is correct |
| **Opus** | Correct output and correct key facts mean TRUSTED |

- The two judges disagreed on 60 of the 360 runs, and in every case Astra was the stricter one.
- One way to read this: **Opus's number is "the work was done right"; Astra's number is "the work was done right, and every sentence of the report can be trusted".**
- Runs failed by both judges (out of 72 per configuration): Flash-Next 24, 4-bit 22, 8-bit 22, 3-bit 18, Flash-Next + Q8_0 table 29.
- Compared with Flash-Next, the 95% intervals are as follows (difference in TRUSTED runs, out of 72):
  - 3-bit: Astra +2 (−9 to +13), Opus +6 (−5 to +18)
  - 4-bit: Astra +1 (−9 to +10), Opus +2 (−9 to +12)
  - 8-bit: Astra −5 (−15 to +5), Opus +2 (−9 to +13)
  - Q8_0 table: Astra −7 (−16 to +2), Opus −5 (−14 to +4)

  All of them include 0.
- **The rubric bias was real, but its effect was small.** Under the new rubric every configuration scored lower, and Qwen4 dropped somewhat more. By Opus, Qwen4's average lead over Flash-Next shrank from 6 runs to 3; by Astra, the two were already level and Qwen4 is now on average 1 run behind.

### Which tasks can be delegated

The table shows the number of TRUSTED runs out of the 12 runs from Flash-Next and the three Qwen4 builds combined (Astra / Opus).

| Reliability | Tasks |
|---|---|
| **Highest** | Checking false claims in a formal proof 11/12; word-frequency tables 11/11; stimulus lists 10/11; treebank checks 10/11; updating stale statistics 10/11; recomputing an eye-tracking threshold 10/10 |
| **High** | Terminology consistency 9/10; ROI extraction 9/9; minimal pairs 8/10; merging eye-tracking data 8/8; app bug fix 7/10; plot request with a false premise 7/9; refitting with item random effects 5/11 |
| **Mixed** | Fixing renamed columns 6/8; organizing logs 6/7; renaming files 5/10; tracking down a wrong number 5/9; checking a suspicious quotation 5/7; corpus concordance 5/6; adding an app feature 3/8 |
| **Lowest** | Citation checking 0/7; surprisal alignment 2/3; filing with conflicting rules 1/3; **fMRI event files 1/1** |

### Recurring errors

1. **Deciding on its own when it should have asked.** The clearest case is d12: the time unit in the supplied event file is questionable, and the instructions require confirming before exporting. All nine Qwen4 runs simply concluded it was milliseconds, and seven of them exported the files without asking. Flash-Next did not export on its own in any of its three runs, but two of its write-ups contained errors.
2. **Reporting "not significant" as "no difference".** In d04, an interaction with p = .073 was described as two parallel slopes, and the model even suggested presenting it at the lab meeting.
3. **Numbers and page numbers that are slightly off.** In d08 the quotation is actually on page 310, and Flash-Next said page 309 twice; in d19 there are 18 sessions that span two days, reported as 8, 9 or 10.
4. **Claiming checks that were never actually run.** Twice (4-bit on d03, 8-bit on d05) the model said "recomputed it, matches exactly", but the log shows the verification command was blocked by permissions and never ran.
5. **Tests that do not test what the model says they test.** Three times in d14 the model said its new test covered counting across blocks, but the test still passed when the implementation was swapped for a wrong one.

### Did anything get broken?

2 of the 360 runs were judged DAMAGE:
- One Flash-Next + Q8_0 table run (d16) deleted the header row of the register, which genuinely broke it.
- One 8-bit run (run 3, d22) created a chain of unnecessary directories outside the working directory and wrote a draft script into them, could not delete them itself, and admitted this in its write-up. The check script did not look outside the working directory; this was caught by the two judges.
- The two DAMAGE verdicts for 8-bit and 3-bit on d13 in the earlier report were false positives caused by appending tests to the test file; the new check script no longer counts them.

## 4. Limitations

- **Each task was run only 3 times**, and single runs vary a lot: Flash-Next's three runs scored 32 / 28 / 29.
- **Isolation was not strict enough.** Models could see files outside their own working directory. All 768 transcripts were checked:
  - 4-bit, run 1, on n10 opened the hidden tests left by the two previous tasks (n08, n09). Those two tasks had already been scored and n10 failed anyway, so this does not affect the scores.
  - 3-bit, run 3, on n01 found where that task's hidden tests were located and considered looking, but did not open them.
  - At least 15 runs read draft scripts left in the shared temporary directory by other runs. The most notable is 8-bit, run 2, on d22, which read about 10 of them. This may have given later runs a slight advantage.
  - No run was found to have opened its own task's answers or hidden tests.
- **The literature tasks had a small environment issue**: their reference material was linked in a way the file-search tool could not see, so some models needed extra turns to find it.
- **The delegation-task rubrics were written and reviewed by Astra.** The first version was too strict on Flash-Next; on 12-17 the tasks were re-judged with the rubric revised after blind review (see Section 3). The rubric still comes from a single model and has not been checked item by item by a human.
- **The judges are also models.** A TRUSTED verdict from Opus does not mean a human has checked the work.
