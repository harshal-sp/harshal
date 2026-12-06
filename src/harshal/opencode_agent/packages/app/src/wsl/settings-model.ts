import type { WslHarshalCheck, WslServerRuntime } from "./types"

export const wslRuntimeRetryable = (runtime: WslServerRuntime) =>
  runtime.kind === "failed" || runtime.kind === "stopped"

export async function enterWslHarshalStep(
  distro: string,
  probe: (distro: string) => Promise<unknown>,
  select: (step: "harshal") => void,
) {
  await probe(distro)
  select("harshal")
}

export function wslHarshalAction(check?: WslHarshalCheck) {
  if (!check) return
  if (!check.resolvedPath) return "Install Harshal"
  if (check.matchesDesktop === false) return "Update Harshal"
}
