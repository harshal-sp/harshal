export * from "./client.js"
export * from "./server.js"

import { createHarshalClient } from "./client.js"
import { createHarshalServer } from "./server.js"
import type { ServerOptions } from "./server.js"

export * as data from "./data.js"

export async function createHarshal(options?: ServerOptions) {
  const server = await createHarshalServer({
    ...options,
  })

  const client = createHarshalClient({
    baseUrl: server.url,
  })

  return {
    client,
    server,
  }
}
