/** An annotation number is issued by a collection, independently of other collections. */
export interface CueId {
  collection: string;
  serial: number;
}

export interface Cue {
  id: CueId;
  text: string;
  tags: string[];
  kept: boolean;
}

export interface Link {
  from: CueId;
  to: CueId;
}

export interface Visit {
  id: CueId;
  distance: number;
}

export interface Query {
  collection?: string;
  tag?: string;
  contains?: string;
  kept?: boolean;
}

export interface TagCount {
  tag: string;
  count: number;
}

export interface Summary {
  selected: CueId[];
  kept: number;
  tags: TagCount[];
}

export interface LegacyCue {
  id: number;
  text: string;
  tags: string[];
  kept: boolean;
}

export interface LegacyArchive {
  version: 1;
  collection: string;
  cues: LegacyCue[];
  links: [number, number][];
}

export interface Archive {
  version: 2;
  cues: Cue[];
  links: Link[];
}

export interface Workspace {
  put(cue: Cue): void;
  get(id: CueId): Cue | undefined;
  remove(id: CueId): boolean;
  connect(from: CueId, to: CueId): void;
  disconnect(from: CueId, to: CueId): boolean;
  near(start: CueId, depth: number): Visit[];
  trace(from: CueId, to: CueId): CueId[] | undefined;
  report(query?: Query): Summary;
  load(input: Archive | LegacyArchive): void;
  save(): Archive;
}

export interface Bookmark {
  id: CueId;
  label: string;
}

export type BookmarkIssue = "missing tab" | "bad key" | "missing cue";

export interface BookmarkResult {
  entries: Bookmark[];
  issues: { line: number; reason: BookmarkIssue }[];
}
