import { Config } from "effect"

export function truthy(key: string) {
  const value = process.env[key]?.toLowerCase()
  return value === "true" || value === "1"
}

const copy = process.env["HARSHAL_EXPERIMENTAL_DISABLE_COPY_ON_SELECT"]
const fff = process.env["HARSHAL_DISABLE_FFF"]

function enabledByExperimental(key: string) {
  return process.env[key] === undefined ? truthy("HARSHAL_EXPERIMENTAL") : truthy(key)
}

export const Flag = {
  OTEL_EXPORTER_OTLP_ENDPOINT: process.env["OTEL_EXPORTER_OTLP_ENDPOINT"],
  OTEL_EXPORTER_OTLP_HEADERS: process.env["OTEL_EXPORTER_OTLP_HEADERS"],

  HARSHAL_AUTO_HEAP_SNAPSHOT: truthy("HARSHAL_AUTO_HEAP_SNAPSHOT"),
  HARSHAL_GIT_BASH_PATH: process.env["HARSHAL_GIT_BASH_PATH"],
  HARSHAL_CONFIG: process.env["HARSHAL_CONFIG"],
  HARSHAL_CONFIG_CONTENT: process.env["HARSHAL_CONFIG_CONTENT"],
  HARSHAL_DISABLE_AUTOUPDATE: truthy("HARSHAL_DISABLE_AUTOUPDATE"),
  HARSHAL_ALWAYS_NOTIFY_UPDATE: truthy("HARSHAL_ALWAYS_NOTIFY_UPDATE"),
  HARSHAL_DISABLE_PRUNE: truthy("HARSHAL_DISABLE_PRUNE"),
  HARSHAL_DISABLE_TERMINAL_TITLE: truthy("HARSHAL_DISABLE_TERMINAL_TITLE"),
  HARSHAL_SHOW_TTFD: truthy("HARSHAL_SHOW_TTFD"),
  HARSHAL_DISABLE_AUTOCOMPACT: truthy("HARSHAL_DISABLE_AUTOCOMPACT"),
  HARSHAL_DISABLE_MODELS_FETCH: truthy("HARSHAL_DISABLE_MODELS_FETCH"),
  HARSHAL_DISABLE_MOUSE: truthy("HARSHAL_DISABLE_MOUSE"),
  HARSHAL_FAKE_VCS: process.env["HARSHAL_FAKE_VCS"],
  HARSHAL_SERVER_PASSWORD: process.env["HARSHAL_SERVER_PASSWORD"],
  HARSHAL_SERVER_USERNAME: process.env["HARSHAL_SERVER_USERNAME"],
  HARSHAL_DISABLE_FFF: fff === undefined ? process.platform === "win32" : truthy("HARSHAL_DISABLE_FFF"),

  // Experimental
  HARSHAL_EXPERIMENTAL_FILEWATCHER: Config.boolean("HARSHAL_EXPERIMENTAL_FILEWATCHER").pipe(
    Config.withDefault(false),
  ),
  HARSHAL_EXPERIMENTAL_DISABLE_FILEWATCHER: Config.boolean("HARSHAL_EXPERIMENTAL_DISABLE_FILEWATCHER").pipe(
    Config.withDefault(false),
  ),
  HARSHAL_EXPERIMENTAL_DISABLE_COPY_ON_SELECT:
    copy === undefined ? process.platform === "win32" : truthy("HARSHAL_EXPERIMENTAL_DISABLE_COPY_ON_SELECT"),
  HARSHAL_MODELS_URL: process.env["HARSHAL_MODELS_URL"],
  HARSHAL_MODELS_PATH: process.env["HARSHAL_MODELS_PATH"],
  HARSHAL_DB: process.env["HARSHAL_DB"],

  HARSHAL_WORKSPACE_ID: process.env["HARSHAL_WORKSPACE_ID"],
  HARSHAL_EXPERIMENTAL_WORKSPACES: enabledByExperimental("HARSHAL_EXPERIMENTAL_WORKSPACES"),

  // Evaluated at access time (not module load) because tests, the CLI, and
  // external tooling set these env vars at runtime.
  get HARSHAL_DISABLE_PROJECT_CONFIG() {
    return truthy("HARSHAL_DISABLE_PROJECT_CONFIG")
  },
  get HARSHAL_EXPERIMENTAL_REFERENCES() {
    return enabledByExperimental("HARSHAL_EXPERIMENTAL_REFERENCES")
  },
  get HARSHAL_TUI_CONFIG() {
    return process.env["HARSHAL_TUI_CONFIG"]
  },
  get HARSHAL_CONFIG_DIR() {
    return process.env["HARSHAL_CONFIG_DIR"]
  },
  get HARSHAL_PURE() {
    return truthy("HARSHAL_PURE")
  },
  get HARSHAL_PERMISSION() {
    return process.env["HARSHAL_PERMISSION"]
  },
  get HARSHAL_PLUGIN_META_FILE() {
    return process.env["HARSHAL_PLUGIN_META_FILE"]
  },
  get HARSHAL_CLIENT() {
    return process.env["HARSHAL_CLIENT"] ?? "cli"
  },
}
