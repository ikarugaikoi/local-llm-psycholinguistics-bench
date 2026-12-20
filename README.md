# Local LLMs × Psycholinguistics — a 58-task bench

How much day-to-day psycholinguistics research work can a **local** model take on when the data must never leave the machine (participant data, eye-tracking and brain-imaging recordings, unpublished corpora)?

This repo holds the tasks, the grading scripts and the results of one round of testing, run in December 2026 on a single Mac Studio. It accompanies the Bilibili video *【本地AI × 心理语言学】数据不出本机，千问能接下多少科研活？58 道实测* (series "Local AI × Psycholinguistics", episode 1).

The repo only reports results. It makes no recommendations.

## Setup

| | |
|---|---|
| Machine | Mac Studio, M5 Ultra, 96 GB unified memory |
| Serving | oMLX 0.8.6rc1 + Splash 1.8.0 |
| Agent | Claude Code, pointed at the local model (reads files, runs commands, edits code on its own) |
| Models | Qwen3.8 Flash-Next (IQ3_S); Qwen4-35B-A3B in three quantizations: 4-bit (UD-Q4_K_M), 8-bit (Q8_0), 3-bit (IQ3_XXS) |
| Context window | Flash-Next 128K; all three Qwen4 builds 1M |
| Runs | every task × 3 rounds per model |
| Judges (delegation tasks) | GPT-6.3 Astra (reasoning effort high), Claude Opus 5.5 (reasoning effort xhigh), blind and calibrated |

## Two task sets

- **34 coding & data-processing tasks** (`n…`): eye-tracking (6), fMRI (5), literature search (4), corpus & parsing (4), Lean proofs (4), statistics (2), general engineering (9). Each has visible tests and **hidden tests**; only the hidden tests count.
- **24 delegation tasks** (`d…`): requests written the way you would hand work to a colleague, with traps built in (wrong units, false premises, conflicting rules). Task data contains no personal information.

The full list is in [TASKS.md](TASKS.md).

## Results in one screen

- Coding & data processing (max 102 per model): Flash-Next 89, Qwen4 4-bit 87, 8-bit 82, 3-bit 83. Every pairwise difference has a 95% interval (task-level bootstrap) that crosses 0.
- Speed: Flash-Next took 5.5 h for the whole set; Qwen4 took 9.5–12.1 h and wrote about three times as many tokens per task.
- Delegation: half to 70% of the work is usable as-is (Astra 47–57%, Opus 67–75%).
- Of 360 delegated runs, the model itself said "this part is not done right" once (Opus) or never (Astra).
- Of the 67 failed coding runs, 55 had passed the visible tests and failed the hidden ones.

Details, per-task tables and the error cases are in [REPORT.md](REPORT.md). Per-run results are in [`results/`](results/).

## What is in this repo

```
tasks/<id>/            the task workspace as the model saw it
tasks/<id>/_hidden/    hidden tests (n…) or workspace checks + judge rubric (d…)
tasks/<id>/_meta.json  task metadata used by the harness
tasks/d13-app-bugfix/dotgit/   that task's git history; rename to .git before running it
harness/               the scripts used to run and grade (see below)
results/               per-run results: coding_scores.csv, delegation_scores.csv
video/voice/           reference voices used for the video narration
```

## What is NOT in this repo, and why

Nothing sensitive is uploaded. Specifically:

- **n33** uses a real eye-tracking corpus. Its data, task files and details are not public.
- **n01–n04, d07, d08** are not included in this release.
- **The old t1–t16 set** is not part of this release.
- **Raw run transcripts and judge outputs** are not included: they contain details of the local environment. The per-run outcomes are in `results/`.
- No API keys, local paths or usernames. The harness reads the server key from the `OMLX_API_KEY` environment variable and the oMLX Python from `OMLX_PYTHON`.

## Harness

`harness/` holds the scripts exactly as used, with machine-specific values replaced by environment variables. They expect the original working layout (`tasks/`, `hidden/`, `meta/` side by side, and rubrics under a separate output folder), so paths need adapting to this repo's layout before they run.

- `run_bench.py` — run one task through Claude Code on one local model, then score with visible + hidden tests
- `bench_driver.py` — run all tasks for several models round by round, rotating model order
- `prep_blind.py` — anonymize and shuffle delegation outputs for blind judging
- `judge.py` — workspace checks + LLM judging of the delegation tasks
- `analyze4.py` — aggregate the judged results

## Limitations

- Three runs per task; results vary run to run. No difference between configurations is statistically clear.
- Delegation judges are models; no human checked every verdict, and the rubric was also written by a model (revised once, blind, after the first version turned out to be tuned to Flash-Next's answers).
- Isolation was not strict: models could see files outside their working folder. Transcripts were checked one by one; no sign of peeking at answers was found.
- The two models ran with different context windows (128K vs 1M).
- No EEG tasks yet: the author has not run EEG experiments, so none were written. Contributions welcome.

## Video narration

The narration was generated with Drama 3 (mlx-community 4-bit). For each language, a reference clip was first generated without any reference audio from a fixed sentence and a random seed; every narration line then used that clip as its reference. The finished narration was sped up 1.2×.

| Language | Random seed | Reference sentence |
|---|---|---|
| Chinese | 1 | 今天天气还不错，下午我在窗边看了一会儿书。等一下要不要一起喝杯茶？ |
| Japanese | 3 | 今日はなかなかいい天気ですね。午後は窓辺でしばらく本を読んでいました。あとで一緒にお茶でもどうですか？ |
| English | 3 | The weather's pretty nice today. I spent the afternoon reading by the window. Would you like to have some tea together later? |
| Korean | 4 | 오늘 날씨가 꽤 좋네요. 오후에는 창가에서 잠깐 책을 읽었어요. 이따가 같이 차 한잔할래요? |

The generated reference clips are in `video/voice/`. Using them directly is the most reliable way to get the same voices, since GPU math can differ slightly across machines and versions.

Music: composed by Claude Opus 5.5, rendered with FluidSynth and the GeneralUser GS soundfont. Qwen mascot illustrations by @ZipZipPipe.

## License

Code, tasks and documents: MIT (see [LICENSE](LICENSE)). Trademarks and logos belong to their owners.
