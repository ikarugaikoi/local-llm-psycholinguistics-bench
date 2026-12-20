import { sheet } from "./sheet.ts";
const p = sheet({ n:"count?", s:"text", b:"flag?" });
const q = p.pick("n","x").require("n");
// @ts-expect-error duplicate optional output
q.pick("s","x");
// @ts-expect-error cross-method duplicate
q.fill("b","x",false);
// @ts-expect-error unknown source
q.pick("x","y");
// @ts-expect-error already guarded
q.require("n");
// @ts-expect-error now required
q.fill("n","y",0);
// @ts-expect-error initially required
p.require("s");
// @ts-expect-error initially required
p.fill("s","y","");
// @ts-expect-error wrong primitive
p.fill("b","bool",1);
// @ts-expect-error bad descriptor
sheet({bad:"number"});
// @ts-expect-error missing required input
q.run({n:1});
// @ts-expect-error unknown field in a fresh literal
q.run({s:"", x:2});
// @ts-expect-error wrong optional input
q.run({s:"", n:false});
// @ts-expect-error explicit undefined
q.run({s:"", n:undefined});
// @ts-expect-error unknown guard
p.require("x");
// @ts-expect-error unknown fill
p.fill("x","y",0);
