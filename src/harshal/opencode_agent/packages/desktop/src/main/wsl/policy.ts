import type { WslDistroProbe, WslHarshalCheck, WslServerItem } from "../../preload/types"

export function wslServerIdToRestart(servers: WslServerItem[], distro: string) {
  return servers.find((item) => item.config.distro === distro)?.config.id
}

export function clearWslDistroState(
  distroProbes: Record<string, WslDistroProbe>,
  harshalChecks: Record<string, WslHarshalCheck>,
  distro: string,
) {
  const nextDistroProbes = { ...distroProbes }
  const nextHarshalChecks = { ...harshalChecks }
  delete nextDistroProbes[distro]
  delete nextHarshalChecks[distro]
  return { distroProbes: nextDistroProbes, harshalChecks: nextHarshalChecks }
}

export function wslTerminalArgs(distro?: string | null) {
  return ["/c", "start", "", "wsl", ...(distro ? ["-d", distro] : [])]
}

export function requireWslIpcString(name: string, value: unknown) {
  if (typeof value === "string" && value.length > 0) return value
  throw new Error(`Invalid ${name}`)
}
