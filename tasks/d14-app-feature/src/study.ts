export interface Card {
  id: string;
  cue: string;
  choices: [string, string];
  key: 0 | 1;
}

export interface Study {
  label: string;
  practice: Card[];
  blocks: Card[][];
}

function object(input: unknown): Record<string, unknown> {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("Expected an object");
  }
  return input as Record<string, unknown>;
}

function cards(input: unknown): Card[] {
  if (!Array.isArray(input)) throw new Error("Expected a list");
  return input.map(raw => {
    const { id, cue, choices, key } = object(raw);
    if (typeof id !== "string" || typeof cue !== "string") throw new Error("Invalid item");
    if (!Array.isArray(choices) || choices.length !== 2 ||
        !choices.every(text => typeof text === "string")) throw new Error("Invalid choices");
    if (key !== 0 && key !== 1) throw new Error("Invalid answer key");
    return { id, cue, choices: [choices[0], choices[1]], key };
  });
}

export function readStudy(source: string): Study {
  const data = object(JSON.parse(source));
  if (typeof data.label !== "string" || !Array.isArray(data.blocks)) {
    throw new Error("Invalid study header");
  }
  return {
    label: data.label,
    practice: cards(data.practice),
    blocks: data.blocks.map(cards),
  };
}
