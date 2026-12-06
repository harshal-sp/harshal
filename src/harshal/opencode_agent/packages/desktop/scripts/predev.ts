import { $ } from "bun"

await $`bun ./scripts/copy-icons.ts ${process.env.HARSHAL_CHANNEL ?? "dev"}`

await $`cd ../harshal && bun script/build-node.ts`
