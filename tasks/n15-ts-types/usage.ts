import { sheet } from "./sheet.ts";
type Same<A, B> = (<T>() => T extends A ? 1 : 2) extends (<T>() => T extends B ? 1 : 2) ? true : false;
type Check<T extends true> = T;
const p = sheet({ lemma: "text", gaze: "count?", spill: "flag" });
const q = p.pick("lemma", "word").fill("gaze", "ms", 0);
type Receipt = Check<Same<ReturnType<typeof q.run>, { word: string; ms: number } | undefined>>;
q.run({ lemma: "本", spill: true });
