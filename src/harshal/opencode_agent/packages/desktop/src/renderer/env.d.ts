import type { ElectronAPI } from "../preload/types"

declare global {
  interface Window {
    api: ElectronAPI
    __HARSHAL__?: {
      deepLinks?: string[]
    }
  }
}
