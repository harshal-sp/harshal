import { describe, expect } from "bun:test"
import { Effect, Layer } from "effect"
import { AgentV2 } from "@harshal-ai/core/agent"
import { FSUtil } from "@harshal-ai/core/fs-util"
import { SkillPlugin } from "@harshal-ai/core/plugin/skill"
import { SkillV2 } from "@harshal-ai/core/skill"
import { SkillDiscovery } from "@harshal-ai/core/skill/discovery"
import { testEffect } from "../lib/effect"

const it = testEffect(
  SkillV2.layer.pipe(
    Layer.provide(FSUtil.defaultLayer),
    Layer.provide(SkillDiscovery.defaultLayer),
    Layer.provideMerge(AgentV2.locationLayer),
  ),
)

describe("SkillPlugin.Plugin", () => {
  it.effect("registers the built-in customize-harshal skill", () =>
    Effect.gen(function* () {
      const skill = yield* SkillV2.Service
      yield* SkillPlugin.Plugin.effect.pipe(Effect.provideService(SkillV2.Service, skill))

      expect(yield* skill.list()).toContainEqual(
        expect.objectContaining({
          name: "customize-harshal",
          description: expect.stringContaining("harshal's own configuration"),
        }),
      )
    }),
  )
})
