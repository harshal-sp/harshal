import { run as runTui, type TuiInput } from "@harshal-ai/tui"
import { Global } from "@harshal-ai/core/global"
import { Effect } from "effect"

export function run(input: TuiInput) {
  return runTui(input).pipe(Effect.provide(Global.defaultLayer))
}
