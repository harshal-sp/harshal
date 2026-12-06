declare global {
  const HARSHAL_VERSION: string
  const HARSHAL_CHANNEL: string
}

export const InstallationVersion = typeof HARSHAL_VERSION === "string" ? HARSHAL_VERSION : "local"
export const InstallationChannel = typeof HARSHAL_CHANNEL === "string" ? HARSHAL_CHANNEL : "local"
export const InstallationLocal = InstallationChannel === "local"
