import { readStudy } from "./study.ts";
import { timeline } from "./timeline.ts";
import { Player } from "./player.ts";
import type { ChoiceRow } from "./player.ts";

const desk = document.querySelector("main")!;
const file = document.querySelector("input")!;
const saved: ChoiceRow[] = [];
let player: Player;

function button(label: string, press: () => void) {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = () => { press(); draw(); };
  desk.append(el);
}

function draw() {
  const slide = player.current();
  desk.replaceChildren();
  if (!slide) {
    desk.textContent = "終了";
    const link = document.createElement("a");
    link.textContent = "記録を保存";
    link.href = URL.createObjectURL(new Blob([JSON.stringify(saved)], {type:"application/json"}));
    link.download = "choices.json";
    desk.append(link);
    return;
  }
  if (slide.kind === "pause") {
    desk.textContent = slide.text;
    button("続ける", () => player.resume());
    return;
  }
  desk.textContent = slide.card.cue;
  button(slide.card.choices[0], () => player.choose(0));
  button(slide.card.choices[1], () => player.choose(1));
}

file.onchange = async () => {
  const input = file.files?.[0];
  if (!input) return;
  const study = readStudy(await input.text());
  document.title = study.label;
  saved.length = 0;
  player = new Player(timeline(study), () => performance.now(), row => saved.push(row));
  draw();
};
