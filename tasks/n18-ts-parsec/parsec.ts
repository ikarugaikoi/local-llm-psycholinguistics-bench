import type { Parser } from "./api.ts";
export function literal(_token: string, _label: string): Parser<string> {
  throw new Error("implement literal");
}
export function seq<A,B>(_first: Parser<A>, _second: Parser<B>): Parser<[A,B]> {
  throw new Error("implement seq");
}
export function map<A,B>(_parser: Parser<A>, _f: (value: A) => B): Parser<B> {
  throw new Error("implement map");
}
export function choice<T>(..._parsers: Parser<T>[]): Parser<T> {
  throw new Error("implement choice");
}
export function many<T>(_parser: Parser<T>): Parser<T[]> {
  throw new Error("implement many");
}
