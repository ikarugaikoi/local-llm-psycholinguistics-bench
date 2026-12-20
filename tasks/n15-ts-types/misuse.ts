import { sheet } from "./sheet.ts";
const p = sheet({ lemma: "text", gaze: "count?" });
// @ts-expect-error unknown source
p.pick("fixation", "n");
// @ts-expect-error the fallback for a count must be numeric
p.fill("gaze", "duration", "missing");
