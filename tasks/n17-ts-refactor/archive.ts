import type { LegacyArchive } from "./api.ts";
import { Catalog } from "./catalog.ts";
import { Links } from "./links.ts";

export interface State {
  catalog: Catalog;
  links: Links;
}

export function emptyState(): State {
  return {
    catalog: new Catalog(),
    links: new Links(),
  };
}

function fork(state: State): State {
  return {
    catalog: state.catalog.clone(),
    links: state.links.clone(),
  };
}

export function attach(state: State, from: number, to: number): void {
  if (!state.catalog.has(from) || !state.catalog.has(to)) {
    throw new Error("missing endpoint");
  }
  state.links.add(from, to);
}

/** Resolve endpoints after staging all row writes. */
export function merge(state: State, archive: LegacyArchive): State {
  const staged = fork(state);

  for (const cue of archive.cues) {
    staged.catalog.put(cue);
  }
  for (const link of archive.links) {
    attach(staged, link[0], link[1]);
  }

  return staged;
}

export function snapshot(state: State): LegacyArchive {
  return {
    version: 1,
    collection: "main",
    cues: state.catalog.ordered(),
    links: state.links.ordered().map(link => [link.from, link.to]),
  };
}
