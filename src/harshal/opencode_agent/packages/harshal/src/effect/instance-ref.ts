import { Context } from "effect"
import type { InstanceContext } from "@/project/instance-context"
import type { WorkspaceV2 } from "@harshal-ai/core/workspace"

export const InstanceRef = Context.Reference<InstanceContext | undefined>("~harshal/InstanceRef", {
  defaultValue: () => undefined,
})

export const WorkspaceRef = Context.Reference<WorkspaceV2.ID | undefined>("~harshal/WorkspaceRef", {
  defaultValue: () => undefined,
})
