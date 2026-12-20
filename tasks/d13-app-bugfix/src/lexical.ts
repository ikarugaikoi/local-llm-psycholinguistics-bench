import type { Channel, Key, LexicalCard, Receipt } from "./model.ts";

// Keep the response listener alive during feedback. The booth can use a space
// pedal, while tablets send a Continue click through the rendered view.
export function lexical(card: LexicalCard, channel: Channel): () => void {
  const station = channel.station;
  let live = true;
  let receipt: Receipt | undefined;

  station.show({ kind: "decision", word: card.word });
  const onset = station.now();

  function advance() {
    if (!live || !receipt) return;
    channel.finished(receipt);
  }

  function respond(key: Key) {
    if (!live) return;
    if (receipt) {
      if (key === "space") advance();
      return;
    }
    if (key !== "f" && key !== "j") return;

    const correct = key === card.expected;
    receipt = {
      answer: key,
      correct,
      rt: Math.round(station.now() - onset),
      regionTimes: [],
    };

    if (!card.feedback) {
      advance();
      return;
    }
    channel.observed(receipt);
    station.show({ kind: "feedback", correct, advance });
  }

  const release = station.listen(respond);
  return () => {
    live = false;
    release();
  };
}
