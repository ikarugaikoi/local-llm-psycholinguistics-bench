type Kind = "text" | "count" | "flag";
type Descriptor = Kind | `${Kind}?`;

// Replace the provisional types as part of the implementation.
export function sheet<const S extends Readonly<Record<string, Descriptor>>>(_schema: S) {
  return {
    pick(_key: string, _alias: string) { throw new Error("implement pick"); },
    fill(_key: string, _alias: string, _fallback: unknown) { throw new Error("implement fill"); },
    require(_key: string) { throw new Error("implement require"); },
    run(_row: unknown): {} | undefined { throw new Error("implement run"); }
  };
}
