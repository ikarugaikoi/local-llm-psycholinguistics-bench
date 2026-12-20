export function compareText(left: string, right: string): number {
  if (left < right) return -1;
  if (left > right) return 1;
  return 0;
}

export function compareId(left: number, right: number): number {
  return left - right;
}

export function keyOf(id: number): string {
  return String(id);
}

function serialFrom(text: string): number | undefined {
  if (!/^(0|[1-9][0-9]*)$/.test(text)) {
    return undefined;
  }
  const value = Number(text);
  if (!Number.isSafeInteger(value)) {
    return undefined;
  }
  return value;
}

export function readKey(text: string): number | undefined {
  return serialFrom(text);
}
