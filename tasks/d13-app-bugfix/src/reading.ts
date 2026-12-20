import type { Channel, ReadingCard } from "./model.ts";

export function reading(card: ReadingCard, channel: Channel): () => void {
  const station = channel.station;
  const times: number[] = [];
  let index = 0;
  let live = true;
  let shown = 0;

  function paint() {
    station.show({
      kind: "reading",
      word: card.regions[index],
      index,
      total: card.regions.length,
    });
    shown = station.now();
  }

  paint();
  const detach = station.listen(key => {
    if (!live || key !== "space") return;
    times.push(Math.round(station.now() - shown));
    index += 1;
    if (index < card.regions.length) {
      paint();
      return;
    }
    channel.finished({
      answer: "space",
      correct: null,
      rt: times.reduce((sum, part) => sum + part, 0),
      regionTimes: times.slice(),
    });
  });

  return () => {
    live = false;
    detach();
  };
}
