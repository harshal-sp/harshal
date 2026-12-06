/// <reference path="../markdown.d.ts" />

export * as SkillPlugin from "./skill"

import { Effect } from "effect"
import { PluginV2 } from "../plugin"
import { AbsolutePath } from "../schema"
import { SkillV2 } from "../skill"
import customizeHarshalContent from "./skill/customize-harshal.md" with { type: "text" }

export const CustomizeHarshalContent = customizeHarshalContent

export const Plugin = PluginV2.define({
  id: PluginV2.ID.make("skill"),
  effect: Effect.gen(function* () {
    const skill = yield* SkillV2.Service
    const transform = yield* skill.transform()

    yield* transform((editor) => {
      editor.source(
        new SkillV2.EmbeddedSource({
          type: "embedded",
          skill: new SkillV2.Info({
            name: "customize-harshal",
            description:
              "Use ONLY when the user is editing or creating harshal's own configuration: harshal.json, harshal.jsonc, files under .harshal/, or files under ~/.config/harshal/. Also use when creating or fixing harshal agents, subagents, commands, skills, plugins, MCP servers, or permission rules. Do not use for the user's own application code, or for any project that is not configuring harshal itself.",
            location: AbsolutePath.make("/builtin/customize-harshal.md"),
            content: CustomizeHarshalContent,
          }),
        }),
      )
    })
  }),
})
