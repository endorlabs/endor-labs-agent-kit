export type TabId = 'fleet' | 'runs' | 'findings' | 'next'

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'unknown'

/**
 * Endor distinguishes confirmed reachability from potential reachability, and
 * so does this: `potential` is what `Potentially Reachable` means and is never
 * reported as `reachable`.
 */
export type Reach = 'reachable' | 'potential' | 'unreachable' | 'unknown'

/** `other` covers the recommendations that carry no CVE: unpinned deps and the like. */
export type Kind = 'vuln' | 'malware' | 'secret' | 'sast' | 'license' | 'other'

export type RunStatus = 'running' | 'done' | 'failed' | 'denied'

/** One Endor workflow agent the session has dispatched. */
export type AgentRun = {
  /** The subagent's id once it started, else the Agent call's id. */
  id: string
  /** The resolved agent type, e.g. `ai-plugins:findings-browser`. */
  type: string
  /** The agent's short name, e.g. `findings-browser`. */
  slug: string
  /** What the caller said the task was. */
  task: string
  startedAt: number
  endedAt?: number
  status: RunStatus
  /** The last evidence call seen in the agent's loop. */
  step?: string
  /** How many tool calls the agent has made. */
  calls: number
  /** The opening of the agent's answer, once it has one. */
  summary?: string
  /** How many findings were harvested out of this run. */
  found: number
}

/** A finding parsed out of Endor agent output or Endor tool results. */
export type Finding = {
  /** CVE / GHSA id, or a synthesized key for findings that carry none. */
  id: string
  /** What to draw in place of a synthesized id, e.g. `unpinned version`. */
  label?: string
  kind: Kind
  severity: Severity
  reachable: Reach
  /** The package the line named, when it named one. */
  pkg?: string
  /** Whether the line called the dependency direct or transitive. */
  dependency?: 'direct' | 'transitive'
  /** The line the finding was read from, trimmed. */
  note?: string
  /** The run or tool the evidence came from. */
  source: string
  at: number
}

declare module 'claude-code' {
  interface PluginState {
    'endor-command-center': {
      tab: TabId
      runs: AgentRun[]
      findings: Finding[]
      seen: string[]
      pick: string | null
    }
  }
}
