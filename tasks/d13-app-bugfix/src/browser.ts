import type { Key, Screen, Station } from "./model.ts";

function textElement(tag: "p" | "h2", text: string): HTMLElement {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function action(text: string, onClick: () => void): HTMLButtonElement {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = text;
  button.addEventListener("click", onClick);
  return button;
}

function mappedKey(event: KeyboardEvent): Key | undefined {
  if (event.altKey || event.ctrlKey || event.metaKey || event.repeat) return;
  if (event.code === "Space") return "space";
  if (event.code === "KeyF") return "f";
  if (event.code === "KeyJ") return "j";
}

export class BrowserStation implements Station {
  private stage: HTMLElement;
  private inputs = new Set<(key: Key) => void>();

  constructor(stage: HTMLElement) {
    this.stage = stage;
  }

  now(): number {
    return performance.now();
  }

  private press(key: Key) {
    for (const handler of [...this.inputs]) handler(key);
  }

  private keydown = (event: KeyboardEvent) => {
    const key = mappedKey(event);
    if (key === undefined) return;
    event.preventDefault();
    this.press(key);
  };

  listen(handler: (key: Key) => void): () => void {
    if (!this.inputs.size) document.addEventListener("keydown", this.keydown);
    this.inputs.add(handler);
    return () => {
      this.inputs.delete(handler);
      if (!this.inputs.size) document.removeEventListener("keydown", this.keydown);
    };
  }

  show(screen: Screen) {
    this.stage.replaceChildren();
    switch (screen.kind) {
      case "decision":
        this.stage.append(
          textElement("h2", screen.word),
          action("語 (F)", () => this.press("f")),
          action("非語 (J)", () => this.press("j")),
        );
        break;
      case "reading":
        this.stage.append(
          textElement("h2", screen.word),
          textElement("p", (screen.index + 1) + " / " + screen.total),
          action("次へ", () => this.press("space")),
        );
        break;
      case "feedback":
        this.stage.append(
          textElement("h2", screen.correct ? "正解です" : "もう一度確認しましょう"),
          action("続ける", screen.advance),
        );
        break;
      case "closed":
        this.stage.append(textElement("p", screen.reason === "finished" ? "終了" : "中断"));
        break;
    }
  }
}
