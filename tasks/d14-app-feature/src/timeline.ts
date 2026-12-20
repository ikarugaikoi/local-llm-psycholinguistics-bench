import type { Card, Study } from "./study.ts";

export type Slide =
  | { kind: "pause"; text: string }
  | { kind: "choice"; card: Card; block: number; practice: boolean };

export const messages = {
  welcome: "準備ができたら始めてください。",
  rest: "少し休憩しましょう。準備ができたら続けてください。",
};

export function timeline(study: Study): Slide[] {
  const slides: Slide[] = [{ kind: "pause", text: messages.welcome }];
  for (const card of study.practice) {
    slides.push({ kind: "choice", card, block: 0, practice: true });
  }
  for (const [index, group] of study.blocks.entries()) {
    for (const card of group) {
      slides.push({ kind: "choice", card, block: index + 1, practice: false });
    }
  }
  return slides;
}
