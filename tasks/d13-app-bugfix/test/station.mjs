export function desk() {
  let tick = 1000;
  let current;
  const listeners = new Set();
  return {
    now: () => tick,
    show: value => { current = value; },
    screen: () => current,
    elapse: ms => { tick += ms; },
    listen(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    press(key) {
      for (const receive of [...listeners]) receive(key);
    },
  };
}

export const word = {
  item: "demo", block: "demo", practice: false,
  kind: "lexical", word: "柱", expected: "f", feedback: false,
};
