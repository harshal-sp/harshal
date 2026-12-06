// @ts-nocheck

import { Harshal } from "@harshal-ai/core"
import { ReadTool } from "@harshal-ai/core/tools"

const harshal = Harshal.make({})

harshal.tool.add(ReadTool)

harshal.tool.add({
  name: "bash",
  schema: {
    type: "object",
    properties: {
      command: {
        type: "string",
        description: "The command to run.",
      },
    },
    required: ["command"],
  },
  execute(input, ctx) {},
})

harshal.auth.add({
  provider: "openai",
  type: "api",
  value: process.env.OPENAI_API_KEY,
})

harshal.agent.add({
  name: "build",
  permissions: [],
  model: {
    id: "gpt-5-5",
    provider: "openai",
    variant: "xhigh",
  },
})

const sessionID = await harshal.session.create({
  agent: "build",
})

harshal.subscribe((event) => {
  console.log(event)
})

await harshal.session.prompt({
  sessionID,
  text: "hey what is up",
})

await harshal.session.prompt({
  sessionID,
  text: "what is up with this",
  files: [
    {
      mime: "image/png",
      uri: "data:image/png;base64,xxxx",
    },
  ],
})

await harshal.session.wait()

console.log(await harshal.session.messages(sessionID))
