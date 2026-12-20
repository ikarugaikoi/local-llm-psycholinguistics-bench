import type { Slide } from "./timeline.ts";

export interface ChoiceRow {
  block: number;
  id: string;
  practice: boolean;
  button: 0 | 1;
  correct: boolean;
  ms: number;
}

export class Player {
  private slides: Slide[];
  private position = 0;
  private onset: number;
  private clock: () => number;
  private save: (row: ChoiceRow) => void;

  constructor(slides: Slide[], clock: () => number, save: (row: ChoiceRow) => void) {
    this.slides = slides.slice();
    this.clock = clock;
    this.save = save;
    this.onset = clock();
  }

  current(): Slide | undefined {
    return this.slides[this.position];
  }

  private next() {
    this.position += 1;
    this.onset = this.clock();
  }

  resume() {
    if (this.current()?.kind === "pause") this.next();
  }

  choose(button: 0 | 1) {
    const slide = this.current();
    if (slide?.kind !== "choice") return;
    this.save({
      block: slide.block,
      id: slide.card.id,
      practice: slide.practice,
      button,
      correct: slide.card.key === button,
      ms: Math.round(this.clock() - this.onset),
    });
    this.next();
  }
}
