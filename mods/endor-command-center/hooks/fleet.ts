import type { AgentRun, Finding, Kind, Reach, Severity } from '../types'
import { REACH_WORD } from './look'

/** One Endor workflow agent, as the Agent Kit catalog describes it. */
export type FleetEntry = {
  slug: string
  name: string
  group: string
  hotkey: string
  blurb: string
  /** The prompt a press loads into the composer. */
  ask: string
}

const EVIDENCE = 'Report what the evidence supports and name any data gaps.'
/**
 * Agent Kit 2.2.4 took this clause out of the agents' own prompts, where every
 * read-only agent used to carry it ("Stop agent prompts from restating the
 * Endor authorization boundary"). A dispatch from this pane states it itself
 * rather than inheriting it, so a press cannot dismiss a finding or write a
 * policy whatever the installed kit's prompts happen to say.
 */
const NO_ENDOR_WRITES =
  'Do not dismiss findings, create or change policies or exceptions, or otherwise write Endor state.'
const READ_ONLY = `${EVIDENCE} ${NO_ENDOR_WRITES}`
const APPROVAL =
  'Do not edit files, push branches, open change requests, create tickets, dismiss findings or create exception policies without my explicit approval.'

/**
 * The Agent Kit fleet, in the order a responder wants it: investigate, then
 * remediate, then respond, then posture, then repair the setup.
 */
export const FLEET: readonly FleetEntry[] = [
  {
    slug: 'findings-browser',
    name: 'Findings Browser',
    group: 'Investigate',
    hotkey: 'a',
    blurb: 'Browse and filter existing findings',
    ask: `Use the findings-browser agent to list the current Endor findings for this repository. Order them critical-reachable first and show reachability alongside severity for every finding. ${READ_ONLY}`,
  },
  {
    slug: 'vulnerability-explainer',
    name: 'Vulnerability Explainer',
    group: 'Investigate',
    hotkey: 'b',
    blurb: 'Severity, exploitability, fixed versions',
    // The clause leads, because the tail is the open stub a press leaves
    // under the cursor for the subject to be typed or appended onto.
    ask: `Use the vulnerability-explainer agent. ${NO_ENDOR_WRITES} Explain `,
  },
  {
    slug: 'dependency-reviewer',
    name: 'Dependency Reviewer',
    group: 'Investigate',
    hotkey: 'c',
    blurb: 'Review a version, a package, or the repo',
    ask: `Use the dependency-reviewer agent to review the dependencies this repository declares, separating direct from transitive. ${READ_ONLY}`,
  },
  {
    slug: 'oss-upgrade-investigator',
    name: 'OSS Upgrade Investigator',
    group: 'Investigate',
    hotkey: 'd',
    blurb: 'Upgrade candidates, risk, code impact',
    ask: `Use the oss-upgrade-investigator agent. ${NO_ENDOR_WRITES} Compare upgrade candidates for `,
  },
  {
    slug: 'remediation-planning',
    name: 'Remediation Planning',
    group: 'Remediate',
    hotkey: 'e',
    blurb: 'Preview safe fixes, no code changes',
    ask: `Use the remediation-planning agent to preview remediation options for the current Endor findings in this repository. Include total_findings_fixed and upgrade_risk for every candidate. ${READ_ONLY}`,
  },
  {
    slug: 'sca-remediation',
    name: 'SCA Remediation',
    group: 'Remediate',
    hotkey: 'f',
    blurb: 'Plan and apply dependency fixes',
    ask: `Use the sca-remediation agent to plan dependency-vulnerability fixes for this repository. ${APPROVAL}`,
  },
  {
    slug: 'ai-sast-remediation',
    name: 'AI SAST Remediation',
    group: 'Remediate',
    hotkey: 'g',
    blurb: 'Triage AI SAST, prepare targeted fixes',
    ask: `Use the ai-sast-remediation agent to triage the Endor AI SAST findings for this repository against the real source. ${APPROVAL}`,
  },
  {
    slug: 'malware-responder',
    name: 'Malware Responder',
    group: 'Respond',
    hotkey: 'h',
    blurb: 'Correlate malware intel with inventory',
    ask: `Use the malware-responder agent to assess this namespace's exposure to current supply-chain malware intelligence, across child namespaces. Separate confirmed exposure from possible exposure and from insufficient data. ${NO_ENDOR_WRITES}`,
  },
  {
    slug: 'cicd-posture',
    name: 'CI/CD Posture',
    group: 'Posture',
    hotkey: 'i',
    blurb: 'Score CI/CD and supply-chain posture',
    ask: `Use the cicd-posture agent to score the CI/CD and software supply-chain posture of this repository, with prioritized improvements and explicit data gaps. ${NO_ENDOR_WRITES}`,
  },
  {
    slug: 'configuration-automation',
    name: 'Configuration Automation',
    group: 'Posture',
    hotkey: 'j',
    blurb: 'Onboarding and branch coverage gaps',
    ask: `Use the configuration-automation agent to find GitHub-to-Endor onboarding, monitored-branch and scan-profile coverage gaps. ${READ_ONLY}`,
  },
  {
    slug: 'troubleshooting',
    name: 'Troubleshooting',
    group: 'Repair',
    hotkey: 'k',
    blurb: 'Diagnose setup, auth and scan problems',
    ask: `Use the troubleshooting agent to diagnose the Endor setup, authentication or scanning problem in this session and recommend the lowest-friction repair. ${READ_ONLY}`,
  },
]

const BY_SLUG = new Map(FLEET.map(one => [one.slug, one]))

/** `ai-plugins:findings-browser` and `endor-findings-browser` both reduce. */
export const slugOf = (type: string): string => {
  const tail = type.includes(':') ? type.slice(type.lastIndexOf(':') + 1) : type
  return tail.replace(/^endor-/, '').replace(/-agent$/, '')
}

/** Whether a dispatched agent type belongs to the Endor fleet. */
export const isEndorAgent = (type: string, plugin?: string): boolean =>
  BY_SLUG.has(slugOf(type)) ||
  /endor|ai-plugins/i.test(plugin ?? '') ||
  /endor/i.test(type)

/** Whether a tool call is an Endor evidence lookup worth reading. */
export const isEndorTool = (tool: string, command?: string): boolean =>
  /endor/i.test(tool) || /\bendorctl\b/.test(command ?? '')

const SEV_RANK: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  unknown: 4,
}

const REACH_RANK: Record<Reach, number> = {
  reachable: 0,
  potential: 1,
  unknown: 2,
  unreachable: 3,
}

/**
 * Priority order: severity leads, reachability breaks the tie, so a run reads
 * critical reachable, critical potentially reachable, critical unknown,
 * critical unreachable, then high, and so on down. The id breaks a remaining
 * tie so the order is stable.
 */
export const byPriority = (a: Finding, b: Finding): number =>
  SEV_RANK[a.severity] - SEV_RANK[b.severity] ||
  REACH_RANK[a.reachable] - REACH_RANK[b.reachable] ||
  a.id.localeCompare(b.id)

/** How a reachability reads in a sentence. */
export const reachWord = (reach: Reach): string =>
  reach === 'potential' ? 'potentially reachable' : reach

const ID_RE = /\b(?:CVE-\d{4}-\d{4,7}|GHSA-[0-9a-z]{4}-[0-9a-z]{4}-[0-9a-z]{4})\b/gi

const severityOf = (line: string): Severity =>
  /\bcritical\b/i.test(line)
    ? 'critical'
    : /\bhigh\b/i.test(line)
      ? 'high'
      : /\b(?:medium|moderate)\b/i.test(line)
        ? 'medium'
        : /\blow\b/i.test(line)
          ? 'low'
          : 'unknown'

/** `no reachability tag was returned` says nothing was determined, not that it is unreachable. */
const NO_SIGNAL =
  /\bno\s+reachability\s+(?:tag|data|signal|information|evidence|result)/i
const UNREACHABLE =
  /\bunreachable\b|\bnot\s+reachable\b|\bnon[-\s]reachable\b|\breachability:\s*(?:no|false|none|unreachable)\b/i
const POTENTIAL = /\b(?:potentially|possibly|maybe)\s+reachable\b/i
const REACHABLE = /\breachable\b|\breachability:\s*(?:yes|true)\b/i

/**
 * Read in this order on purpose: the absence of a signal first, then the
 * negations, then the hedge, then the plain word. `Potentially Reachable` is
 * never reported as reachable, and `reachability` on its own — as in "we could
 * not determine reachability" — is not the word `reachable` and matches none
 * of these, so it stays unknown.
 */
const reachOf = (line: string): Reach =>
  NO_SIGNAL.test(line)
    ? 'unknown'
    : UNREACHABLE.test(line)
      ? 'unreachable'
      : POTENTIAL.test(line)
        ? 'potential'
        : REACHABLE.test(line)
          ? 'reachable'
          : 'unknown'

/** The kind the words name, or undefined where they name none. */
const kindOf = (line: string): Kind | undefined =>
  /\bmalware\b|\bmalicious\b/i.test(line)
    ? 'malware'
    : /\bsecret\b|\bcredential\b|\bapi[\s-]?key\b|\btoken leak\b/i.test(line)
      ? 'secret'
      : /\bsast\b|\bcwe-|\binjection\b|\bxss\b|\btraversal\b|\bdeserializ/i.test(line)
        ? 'sast'
        : /\blicense\b|\bcopyleft\b|\bgpl\b/i.test(line)
          ? 'license'
          : undefined

const PKG_RE =
  /\b(?:pkg:\/{0,2}[a-z]+\/)?((?:@[a-z0-9._-]+\/)?[a-z0-9][a-z0-9._-]*(?::[a-z0-9._-]+)?@v?\d[0-9a-z.+_-]*)/i

const pkgOf = (line: string): string | undefined => {
  const hit = PKG_RE.exec(line)

  return hit ? hit[1] : undefined
}

/**
 * The package a recommendation is *about*, which is rarely the first one it
 * names: `X directly depends on Y, but the version is not pinned` is a finding
 * about Y, and `License risk for dependency Z` is one about Z.
 */
const subjectOf = (text: string): string | undefined => {
  const named =
    /\bfor dependency\s+(\S+?)[:,.]?(?:\s|$)/i.exec(text) ??
    /\bdepends on\s+(\S+?)[:,.]?(?:\s|$)/i.exec(text)

  return named?.[1] ?? pkgOf(text)
}

const depOf = (line: string): 'direct' | 'transitive' | undefined =>
  /\btransitive\b/i.test(line)
    ? 'transitive'
    : /\bdirect\b/i.test(line)
      ? 'direct'
      : undefined

/** A stable key and a readable name for a finding that carries no CVE. */
const topicOf = (text: string): { key: string; label: string } =>
  /\bnot pinned\b|\bunpinned\b/i.test(text)
    ? { key: 'unpinned', label: 'unpinned version' }
    : /\blicense\b/i.test(text)
      ? { key: 'license', label: 'license risk' }
      : /\bmalware\b|\bmalicious\b/i.test(text)
        ? { key: 'malware', label: 'malware' }
        : {
            key:
              text
                .toLowerCase()
                .replace(/[^a-z0-9\s]/g, '')
                .split(/\s+/)
                .filter(Boolean)
                .slice(0, 3)
                .join('-') || 'finding',
            label: text.split(/\s+/).slice(0, 4).join(' ').toLowerCase(),
          }

/** Which fleet agent is the one to ask about a finding of this kind. */
export const agentFor = (kind: Kind): string =>
  kind === 'malware'
    ? 'malware-responder'
    : kind === 'sast'
      ? 'ai-sast-remediation'
      : kind === 'vuln'
        ? 'vulnerability-explainer'
        : kind === 'secret'
          ? 'findings-browser'
          : 'dependency-reviewer'

/** Keeps whichever of two readings of the same finding says more. */
const merge = (old: Finding, next: Finding): Finding => ({
  ...old,
  severity: old.severity === 'unknown' ? next.severity : old.severity,
  reachable: old.reachable === 'unknown' ? next.reachable : old.reachable,
  label: old.label ?? next.label,
  pkg: old.pkg ?? next.pkg,
  dependency: old.dependency ?? next.dependency,
  note: old.note ?? next.note,
})

const put = (out: Map<string, Finding>, one: Finding): void => {
  const old = out.get(one.id)
  out.set(one.id, old ? merge(old, one) : one)
}

const RULE_RE = /^\s*\+[-+]+\+\s*$/
const ROW_RE = /^\s*\|(.*)\|\s*$/
const DASHES = /^:?-{2,}:?$/

const SEVERITY_HEAD = /^(?:severity|level|risk)$/i
const DESCRIBE_HEAD =
  /description|finding|vulnerability|issue|title|summary|advisory|category|type|kind/i
const PACKAGE_HEAD = /package|component|library|artifact|module/i
/** Columns that say what to do or where it lives, never what the finding is. */
const NOISE_HEAD = /^#$|^no\.?$|remediation|manifest|file|path|^fix$|action|^notes?$/i

type Columns = {
  severity: number
  /** The column that names the finding; -1 where the table has none. */
  describe: number
  /** The column that names the package; -1 where the table has none. */
  pkg: number
  /** Every column worth reading as evidence, description included. */
  read: number[]
}

/**
 * Recognizes any finding table with a severity column and at least one other
 * column that says something about the finding: `endorctl`'s own
 * `SEVERITY | DESCRIPTION | ATTRIBUTES`, and the markdown tables the agents
 * write back, whose columns are theirs to name.
 */
const columnsOf = (cells: readonly string[]): Columns | undefined => {
  const severity = cells.findIndex(one => SEVERITY_HEAD.test(one.trim()))
  if (severity < 0) {
    return undefined
  }
  const rest = cells
    .map((head, column) => ({ head: head.trim(), column }))
    .filter(
      ({ head, column }) =>
        column !== severity && head !== '' && !NOISE_HEAD.test(head),
    )
  if (rest.length === 0) {
    return undefined
  }

  return {
    severity,
    describe: rest.find(one => DESCRIBE_HEAD.test(one.head))?.column ?? -1,
    pkg: rest.find(one => PACKAGE_HEAD.test(one.head))?.column ?? -1,
    read: rest.map(one => one.column),
  }
}

const isDashes = (parts: readonly string[]): boolean =>
  parts.length > 0 && parts.every(one => DASHES.test(one.trim()))

type TableScan = { found: Finding[]; consumed: ReadonlySet<number> }

/**
 * Reads a finding table, in either of the two shapes that reach this pane.
 *
 * `endorctl` prints records fenced by `+---+` rules, each cell wrapped over
 * several lines, so those are reassembled before being read. An agent writes
 * markdown, where one row is one record. The scanner tells them apart by
 * whether a rule introduced the header, and reads both the same way
 * afterwards: severity from its own column, and everything else from the
 * columns worth reading, joined.
 *
 * This is where the findings that carry no CVE come from — license risk,
 * unpinned dependencies, anything reported as a recommendation.
 */
const scanTable = (
  lines: readonly string[],
  source: string,
  at: number,
): TableScan => {
  const out = new Map<string, Finding>()
  const consumed = new Set<number>()
  let columns: Columns | undefined
  let ruled = false
  let wasRule = false
  let cells: string[] = []
  let rows: number[] = []

  const flush = (): void => {
    const held = columns
    if (held && rows.length > 0) {
      const evidence = held.read
        .map(column => (cells[column] ?? '').trim())
        .filter(one => one !== '')
        .join(' ')
      const described = held.describe >= 0 ? (cells[held.describe] ?? '').trim() : ''
      const text = described !== '' ? described : evidence

      if (evidence !== '') {
        const severity = severityOf(cells[held.severity] ?? '')
        const reachable = reachOf(evidence)
        const dependency = depOf(evidence)
        const named = held.pkg >= 0 ? pkgOf(cells[held.pkg] ?? '') : undefined
        const pkg = named ?? subjectOf(text) ?? pkgOf(evidence)
        const note = text.slice(0, 200)
        const ids = evidence.match(ID_RE)

        if (ids) {
          for (const found of ids) {
            put(out, {
              id: found.toUpperCase(),
              kind: kindOf(evidence) ?? 'vuln',
              severity,
              reachable,
              pkg,
              dependency,
              note,
              source,
              at,
            })
          }
        } else {
          const topic = topicOf(evidence)
          put(out, {
            id: `${topic.key}:${pkg ?? 'repository'}`,
            label: topic.label,
            kind: kindOf(evidence) ?? 'other',
            severity,
            reachable,
            pkg,
            dependency,
            note,
            source,
            at,
          })
        }
        for (const row of rows) {
          consumed.add(row)
        }
      }
    }
    cells = []
    rows = []
  }

  lines.forEach((raw, i) => {
    if (RULE_RE.test(raw)) {
      flush()
      consumed.add(i)
      wasRule = true

      return
    }

    const row = ROW_RE.exec(raw)
    if (!row) {
      flush()
      wasRule = false

      return
    }

    const parts = (row[1] ?? '').split('|').map(one => one.trim())

    // `|---|---|` under a markdown header belongs to the table, not to a row.
    if (isDashes(parts)) {
      if (columns) {
        consumed.add(i)
      }
      wasRule = false

      return
    }

    const header = columnsOf(parts)
    if (header) {
      flush()
      columns = header
      // A rule above the header means `endorctl`: records span several lines.
      ruled = wasRule
      consumed.add(i)
      wasRule = false

      return
    }
    wasRule = false
    if (!columns) {
      return
    }

    parts.forEach((part, column) => {
      const held = cells[column] ?? ''
      cells[column] = part === '' ? held : held === '' ? part : `${held} ${part}`
    })
    rows.push(i)

    // Markdown gives a record per row; a ruled table waits for its next rule.
    if (!ruled) {
      flush()
    }
  })
  flush()

  return { found: [...out.values()], consumed }
}

/** `scanTable` on its own, for tests and for callers holding only a table. */
export const harvestTable = (
  text: string,
  source: string,
  at: number,
): Finding[] => scanTable(text.split('\n'), source, at).found

/**
 * Reads findings out of agent prose, markdown tables and `endorctl`'s own
 * table. Everything here is derived from the text the agent or the tool
 * produced — it is a reading aid, not a second source of truth, and the pane
 * says so.
 */
export const harvest = (
  text: string,
  source: string,
  at: number,
): Finding[] => {
  const lines = text.split('\n')
  const table = scanTable(lines, source, at)
  const out = new Map(table.found.map(one => [one.id, one]))

  lines.forEach((raw, i) => {
    // A line the table parser already read is its, not the prose scanner's.
    if (table.consumed.has(i)) {
      return
    }
    const line = raw.trim()
    if (line.length === 0 || line.length > 600) {
      return
    }
    // A table row describes itself, and a neighbouring row describes a
    // different finding, so the line is read first and the line before it only
    // where the line itself is silent — prose that puts the severity on its own
    // line still lands, and a table row never inherits its neighbour's.
    const prev = lines[i - 1] ?? ''
    const sev = severityOf(line) === 'unknown' ? severityOf(prev) : severityOf(line)
    const reach = reachOf(line) === 'unknown' ? reachOf(prev) : reachOf(line)
    const dep = depOf(line) ?? depOf(prev)
    const kind = kindOf(line) ?? kindOf(prev)
    const ids = line.match(ID_RE)

    if (ids) {
      for (const found of ids) {
        put(out, {
          id: found.toUpperCase(),
          kind: kind ?? 'vuln',
          severity: sev,
          reachable: reach,
          pkg: pkgOf(line),
          dependency: dep,
          note: line.slice(0, 200),
          source,
          at,
        })
      }

      return
    }

    // Malware rarely carries a CVE: a named package plus a malware word is
    // enough to list, keyed by the package so it does not duplicate.
    if (/\bmalware\b|\bmalicious package\b/i.test(line)) {
      const pkg = subjectOf(line)
      if (pkg) {
        put(out, {
          id: `malware:${pkg}`,
          label: 'malware',
          kind: 'malware',
          // Malware carries no CVSS: unsaid means treat it as critical.
          severity: sev === 'unknown' ? 'critical' : sev,
          reachable: reach,
          pkg,
          dependency: dep,
          note: line.slice(0, 200),
          source,
          at,
        })
      }
    }
  })

  return [...out.values()]
}

/** Folds newly harvested findings into the ledger, newest evidence winning. */
export const fold = (
  ledger: readonly Finding[],
  fresh: readonly Finding[],
): Finding[] => {
  const out = new Map(ledger.map(one => [one.id, one]))
  for (const one of fresh) {
    put(out, one)
  }

  return [...out.values()].sort(byPriority).slice(0, 400)
}

/** A short label for what an agent is doing right now. */
export const stepOf = (tool: string, command?: string): string => {
  if (command) {
    // `endorctl agent api --agent-id x` reads as `endorctl agent api`: the
    // sub-commands, never the flags that follow them.
    const api = /endorctl\s+([a-z][a-z-]*)(?:\s+([a-z][a-z-]*))?/i.exec(command)
    if (api) {
      return ['endorctl', api[1], api[2]].filter(Boolean).join(' ')
    }
    const resource = /--resource[= ]"?([A-Za-z.]+)/.exec(command)
    if (resource) {
      return `query ${resource[1]}`
    }

    return command.trim().slice(0, 44)
  }

  return tool.startsWith('mcp__')
    ? tool.slice(tool.lastIndexOf('__') + 2)
    : tool
}

export type Proposal = { key: string; label: string; why: string; ask: string }

/** What to show in place of a synthesized id. */
export const nameOf = (one: Finding): string => one.label ?? one.id

export const askOf = (slug: string, tail = ''): string => {
  const one = FLEET.find(each => each.slug === slug)
  return one ? `${one.ask}${tail}` : tail
}

/**
 * The prompt for asking about one finding, routed to the agent that can
 * actually answer for it: a CVE to the explainer, a malware hit to the
 * responder, a dependency recommendation to the reviewer.
 */
export const askAbout = (one: Finding): string => {
  const where = one.pkg ? ` in ${one.pkg}` : ''

  switch (one.kind) {
    case 'vuln':
      return `${askOf('vulnerability-explainer')}${one.id}${
        one.pkg ? ` in the context of ${one.pkg}` : ''
      }. Show reachability alongside severity, and say what is missing.`
    case 'malware':
      return `${askOf('malware-responder')} Start with ${one.pkg ?? one.id}.`
    case 'sast':
      return `${askOf('ai-sast-remediation')} Start with the finding reported as: ${
        one.note ?? one.id
      }`
    case 'secret':
      return `${askOf(
        'findings-browser',
      )} Filter to secrets findings, including the one reported as: ${
        one.note ?? one.id
      }`
    default:
      return `${askOf('dependency-reviewer')} Start with the ${nameOf(
        one,
      )} finding${where}, reported as: ${one.note ?? one.id}`
  }
}

/** What to do next, read off what this session has actually gathered. */
export const proposalsFor = (
  runList: readonly AgentRun[],
  found: readonly Finding[],
): Proposal[] => {
  const out: Proposal[] = []
  const reached = found.filter(one => one.reachable === 'reachable')
  const bad = found.filter(
    one => one.severity === 'critical' || one.severity === 'high',
  )
  const badLive = bad.filter(one => one.reachable === 'reachable')
  const malware = found.filter(one => one.kind === 'malware')
  const sast = found.filter(one => one.kind === 'sast')
  const top = [...found].sort(byPriority)[0]
  const ran = new Set(runList.map(one => one.slug))
  const broke = runList.filter(
    one => one.status === 'failed' || one.status === 'denied',
  )

  if (malware.length > 0) {
    out.push({
      key: 'malware',
      label: 'Assess malware exposure',
      why: `${malware.length} malware signal${malware.length === 1 ? '' : 's'} in the harvested evidence`,
      ask: askOf('malware-responder'),
    })
  }

  if (badLive.length > 0) {
    out.push({
      key: 'plan',
      label: 'Plan the safest fix',
      why: `${badLive.length} critical/high reachable of ${bad.length} critical/high`,
      ask: askOf('remediation-planning'),
    })
  } else if (bad.length > 0) {
    out.push({
      key: 'plan',
      label: 'Plan the safest fix',
      why: `${bad.length} critical/high, none confirmed reachable yet`,
      ask: askOf('remediation-planning'),
    })
  }

  if (sast.length > 0) {
    out.push({
      key: 'sast',
      label: 'Triage the AI SAST findings',
      why: `${sast.length} code-level finding${sast.length === 1 ? '' : 's'} harvested`,
      ask: askOf('ai-sast-remediation'),
    })
  }

  if (top) {
    out.push({
      key: 'explain',
      label: `Ask ${agentFor(top.kind)} about ${nameOf(top)}`,
      why: `${top.severity} · ${REACH_WORD[top.reachable]}${
        top.pkg ? ` · ${top.pkg}` : ''
      }`,
      ask: askAbout(top),
    })
  }

  const [stalled] = broke
  if (stalled) {
    out.push({
      key: 'repair',
      label: 'Diagnose the failed run',
      why: `${stalled.slug} ended ${stalled.status}`,
      ask: askOf('troubleshooting'),
    })
  }

  if (found.length === 0) {
    out.push({
      key: 'browse',
      label: 'Browse the current findings',
      why:
        runList.length === 0
          ? 'no Endor agent has run in this session yet'
          : 'no findings harvested from the runs so far',
      ask: askOf('findings-browser'),
    })
    out.push({
      key: 'onboard',
      label: 'Check onboarding coverage',
      why: 'confirms the repo is monitored before trusting an empty result',
      ask: askOf('configuration-automation'),
    })
  }

  // Posture is proposed only when the evidence names CI/CD. It used to be
  // offered whenever there was room, which made it filler rather than a
  // recommendation — every list ended with it regardless of what was found.
  const pipeline = found.filter(one =>
    /workflow|github action|pipeline|\bci\/?cd\b|runner|build system/i.test(
      `${one.note ?? ''} ${one.pkg ?? ''}`,
    ),
  )
  const [firstPipeline] = pipeline
  if (firstPipeline && !ran.has('cicd-posture')) {
    out.push({
      key: 'posture',
      label: 'Score CI/CD posture',
      why: `${pipeline.length} finding${pipeline.length === 1 ? '' : 's'} touching the pipeline, starting with ${nameOf(firstPipeline)}`,
      ask: askOf('cicd-posture'),
    })
  }

  const [firstReached] = reached
  if (firstReached && !ran.has('oss-upgrade-investigator') && out.length < 5) {
    out.push({
      key: 'upgrade',
      label: 'Investigate an upgrade path',
      why: `${reached.length} reachable finding${reached.length === 1 ? '' : 's'} may clear with one bump`,
      ask: askOf(
        'oss-upgrade-investigator',
        `${firstReached.pkg ?? 'the affected package'}.`,
      ),
    })
  }

  return out.slice(0, 5)
}
