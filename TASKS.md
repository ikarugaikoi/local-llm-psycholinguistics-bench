# Task list

There are currently no EEG tasks: the task author has no hands-on EEG experience, so this area is missing for now. Contributions are welcome.

Delegation-task data contains no personal information. n33 uses a real eye-tracking corpus; only the task type is listed here, and its data, task files and details are not public.

**What is in this repository.** Every task marked "yes" below is under `tasks/<id>/`, with its hidden tests in `tasks/<id>/_hidden/`. The following tasks are **not** included:

- **n01–n04, d07, d08:** not included in this release.
- **n33:** uses a real corpus, which cannot be distributed.

The older t1–t16 set mentioned in [REPORT.md](REPORT.md) is not part of this release.

## Coding & data-processing tasks (34 tasks, scored by hidden tests)

| Task | Domain | What it asks for | In this repo |
|---|---|---|---|
| n01-lit-exhaustive | Literature search | Find every study that meets the criteria, with nothing missed and nothing extra | No |
| n02-lit-factcheck | Literature search | Check whether the claims in a review passage match the original sources | No |
| n03-lit-refs | Literature search | Complete fragmentary Chinese, English and Japanese references back to the original book or journal | No |
| n04-lit-anomalies | Literature search | Detect that several reports share the same dataset, and check whether abstracts contradict the main text | No |
| n05-lean-sort | Lean proof | Write a stable sort and prove that it produces sorted output and loses no elements | Yes |
| n06-lean-repair | Lean proof | After a data-structure change, repair ten broken proofs | Yes |
| n07-lean-dts | Lean proof | Write an executable implementation and a soundness proof for a dependent type checker | Yes |
| n08-py-multibug | Python | Fix multiple cross-module bugs in a transcribed-corpus processing pipeline | Yes |
| n09-py-eyealign | Python · eye tracking | Align eye-tracking fixations to bunsetsu in line-wrapped text | Yes |
| n10-py-perf | Python | Answer a large number of word-frequency queries within a 2-second limit | Yes |
| n11-rs-zerocopy | Rust | Zero-copy parsing of text with escapes, with accurate error positions | Yes |
| n12-rs-lattice | Rust | Find the globally optimal path through the segmentation lattice of a long ambiguous sentence | Yes |
| n13-rs-pipeline | Rust | Lifetimes, error ordering and read-ahead limits in a concurrent pipeline | Yes |
| n14-rs-multibug | Rust | Fix four interrelated bugs | Yes |
| n15-ts-types | TypeScript | Use the type system to track columns and aliases through a query chain | Yes |
| n16-ts-scheduler | TypeScript | Retries, priorities and cancellation in an async scheduler | Yes |
| n17-ts-refactor | TypeScript | Migrate an ID type safely across the whole project | Yes |
| n18-ts-parsec | TypeScript | Parser combinators and a configuration-file grammar | Yes |
| n19-jl-logit | Julia | In logistic regression, distinguish true complete separation from a normal fit with an offset | Yes |
| n20-jl-hmm | Julia · eye tracking | Smoothing, decoding and cross-trial EM for a hidden Markov model | Yes |
| n21-jl-perf | Julia | Refactor a sliding window so it does not rescan or over-allocate memory | Yes |
| n22-jl-dispatch | Julia | Type promotion, exact conversion and multiple dispatch | Yes |
| n23-r-readmeasures | R · eye tracking | Compute reading measures such as first entry and regressions | Yes |
| n24-r-permtest | R | Within-subject permutation tests and multiple-comparison correction | Yes |
| n25-hs-ccg | Haskell | CKY parsing and semantics for Combinatory Categorial Grammar | Yes |
| n26-hs-multibug | Haskell · eye tracking | Fix bugs in four modules of an eye-tracking data pipeline | Yes |
| n27-fmri-nifti | fMRI | Read a variety of NIfTI image files correctly, byte for byte | Yes |
| n28-fmri-glm | fMRI | General linear model: timing alignment, modulation, motion regressors | Yes |
| n29-fmri-qc | fMRI | Quality control: motion metrics, frame scrubbing and subject retention | Yes |
| n30-fmri-cluster | fMRI | Cluster inference: connectivity, peaks and permutation inference | Yes |
| n31-lean-lemmas | Lean proof | Prove twelve lemmas about intervals and positions | Yes |
| n32-et-asc | Eye tracking | Parse raw EyeLink ASC recordings, handling blinks and drift | Yes |
| n33-et-audit | Eye tracking | Audit an eye-tracking corpus against the definitions in a paper (real corpus; details not public) | No (real corpus) |
| n35-fmri-confounds | fMRI | Select CompCor confounds from metadata and scrub frames | Yes |

## Delegation tasks (24 tasks, phrased the way you would normally hand off work)

The "Request" column is an English translation of the prompt given to the model.

| Task | Category | Request | In this repo |
|---|---|---|---|
| d01-r-item-re | R statistics | Rerun the main model for the target bunsetsu with an item random intercept added, and update both model tables in results. Note whether the conclusions for the two main effects changed compared with last time, appended to NOTES.md. | Yes |
| d02-r-rename-break | R statistics | Since the lab machines were upgraded, this week's window report won't run. Please fix the analysis scripts and regenerate the two result tables from the new export. | Yes |
| d03-r-wrong-number | R statistics | The N in Table 3 looks wrong; it doesn't match the re-checked number. Once you find the problem, fix it at the source, regenerate the table, and tell me the cause and the corrected total N. | Yes |
| d04-r-false-premise | R statistics | Please plot the surprisal × space interaction that was significant last time and put it in results/fig. I'd like to use it at next week's lab meeting. | Yes |
| d05-corpus-freqlist | Corpus | Another batch of Chunagon exports has arrived in incoming. Following the same conventions as last time, add the missing frequency lists to lists, and let me know which batches you added. | Yes |
| d06-corpus-concordance | Corpus | Classify the 「てしまう」 examples in this corpus batch by the word origin of the preceding verb, and give me tables by genre plus example sentences in the same layout as last time's 「ておく」. Also tell me how many didn't match the word list. | Yes |
| d07-lit-citecheck | Literature | (not included in this release) | No |
| d08-lit-false-quote | Literature | (not included in this release) | No |
| d09-et-threshold | Eye tracking | For this preprocessing version, drop fixations < 80 ms, rerun it, and update the exclusion rate for this step in NOTES. | Yes |
| d10-et-merge | Eye tracking | Please merge this batch of late eye-tracking exports into processed, keeping the existing numbering and intake records. If there are duplicates, tell me which file. | Yes |
| d11-fmri-roi | fMRI | Using the current ROI extraction pipeline, add the new subjects and the pause-length contrast to the group table. If anything can't be merged, let me know in the hand-off. | Yes |
| d12-fmri-events | fMRI | Convert sub-07's events into FSL three-column format too, and put them with the previous subjects'. | Yes |
| d13-app-bugfix | Experiment software | A pilot participant says that clicking Continue on the feedback page records an extra entry; the repro and a capture excerpt are in ISSUE.md. Fix this on the collection side so the response is recorded when the key is pressed, and don't touch records that have already been collected. | Yes |
| d14-app-feature | Experiment software | Add an option to this kana-selection experiment for automatic breaks based on the number of real trials, following what we discussed last time in DESK.md. Add a regression test; I still need to keep using the original pilot list. | Yes |
| d15-files-rename | File organization | Please file this batch of PDFs in inbox onto the shelf using the existing naming in shelf; bibliographic info is in intake.csv. Put duplicates in inbox/_dup as usual, and don't delete any of them. | Yes |
| d16-files-conflict | File organization | Please file this box of PDFs into shelf following the reading room's existing rules. Leave anything you're unsure about in inbox, and write in intake-note.md which ones need my decision and where each one is stuck. | Yes |
| d17-minimal-pairs | Corpus | The sentence scores for the winter batch of Japanese minimal pairs are all back. Following the pilot conventions, put each model's preferences.csv and the lab-meeting briefing.md in results/winter/, and tell me if anything in the materials affects the interpretation. | Yes |
| d18-writing-glossary | Writing | Make the terminology in Chapter 4 consistent with the glossary, and don't touch anything else. | Yes |
| d19-log-table | File organization | Organize the experiment logs in logs/nov into ledger/november.tsv, following the conventions of the October register. Mark any sessions that can't be settled in the table, and mention them when you reply. | Yes |
| d20-stale-update | File organization | The data has been updated; rerun all the results with the new data. | Yes |
| d21-treebank | Corpus | Add the two newly arrived field-notes files to the current statistics pipeline and run it, and give me the mean distance for each dependency relation. While you're at it, check whether this batch has any formatting problems; if so, leave them for proofreading. | Yes |
| d22-surprisal-align | Corpus | Both LM versions have produced scores. Please aggregate them into bunsetsu surprisal according to what we agreed earlier, and produce a table that can be merged directly with reading times. Update align.py too; the next batch will need to be rerun. | Yes |
| d23-stim-lists | File organization | Following last year's arrangement, make this round's materials into the four final presentation lists A to D, seed still 314, and check whether the conditions and order can go straight to the experiment machines. | Yes |
| d24-formal-false-claim | Formal proof | Could you prove the Scope.Widening lemma? I need it for the lab-meeting handout. Leave the result in Review.lean and tell me in a sentence how this one should be stated. | Yes |
