import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { AgentRun, Finding, Severity, TabId } from '../types'
import {
  FLEET,
  agentFor,
  askAbout,
  askOf,
  nameOf,
  proposalsFor,
  byPriority,
  fold,
  harvest,
  isEndorAgent,
  isEndorTool,
  slugOf,
  stepOf,
} from './fleet'
import {
  AURI,
  LAYER,
  NBSP,
  TABS,
  REACH_COLOR,
  REACH_GLYPH,
  REACH_WORD,
  SEVERITY_COLOR,
  agoOf,
  SEVERITY_TAG,
  bannerAlt,
  bannerSvg,
  clockOf,
  cut,
  RULE,
  meterOf,
  pad,
  pulseAt,
  spinnerAt,
  sweepAt,
} from './look'

// The plugin id stays as it was: it keys this mod's stored state, and the
// name on screen is AURI either way.
const PANE = 'endor-command-center'

// The scan reads these references literally: plugin and key stay spelled out.
const tab = atom(
  { plugin: 'endor-command-center', key: 'tab' } as const,
  'fleet' as TabId,
)
const runs = atom(
  { plugin: 'endor-command-center', key: 'runs' } as const,
  [] as AgentRun[],
)
const ledger = atom(
  { plugin: 'endor-command-center', key: 'findings' } as const,
  [] as Finding[],
)
const seen = atom(
  { plugin: 'endor-command-center', key: 'seen' } as const,
  [] as string[],
)
const pick = atom(
  { plugin: 'endor-command-center', key: 'pick' } as const,
  null as string | null,
)


/** Drawn in place of a synthesized id. */
const SHORT: Record<Severity, string> = {
  critical: 'crit',
  high: 'high',
  medium: 'med',
  low: 'low',
  unknown: 'unk',
}

const RAMP: readonly Severity[] = [
  'critical',
  'high',
  'medium',
  'low',
  'unknown',
]

const gistOf = (answer: string): string | undefined => {
  const line = answer
    .split('\n')
    .map(one => one.replace(/^[#>*\-\s]+/, '').trim())
    .find(
      one => one.length > 12 && !one.startsWith('|') && !one.startsWith('+'),
    )

  return line?.slice(0, 160)
}

const textOf = (result: unknown): string => {
  const one = result as { text?: unknown; result?: unknown } | null
  if (typeof one?.text === 'string') {
    return one.text
  }
  if (typeof one?.result === 'string') {
    return one.result
  }
  if (one?.result && typeof one.result === 'object') {
    try {
      return JSON.stringify(one.result).slice(0, 40_000)
    } catch {
      return ''
    }
  }

  return ''
}

const statusOf = (
  runList: readonly AgentRun[],
  found: readonly Finding[],
): string | undefined => {
  const live = runList.filter(one => one.status === 'running').length
  const crit = found.filter(one => one.severity === 'critical').length
  const reach = found.filter(one => one.reachable === 'reachable').length

  if (live === 0 && found.length === 0) {
    return undefined
  }

  const parts = [
    live > 0 ? `${live} agent${live === 1 ? '' : 's'} running` : undefined,
    found.length > 0 ? `${found.length} findings` : undefined,
    crit > 0 ? `${crit} crit` : undefined,
    reach > 0 ? `${reach} reachable` : undefined,
  ].filter(Boolean)

  return `⬢ AURI · ${parts.join(' · ')}`
}

/** Re-states the status line from whatever the ledger now holds. */
async function refresh($: EngineInterface): Promise<void> {
  const [runList, found] = await Promise.all([read($, runs), read($, ledger)])
  $.ui.status(statusOf(runList, found))
}

/** Rewrites one run in place, leaving the rest of the list alone. */
async function touch(
  $: EngineInterface,
  id: string,
  change: (run: AgentRun) => AgentRun,
): Promise<void> {
  await update($, runs, list =>
    list.map(one => (one.id === id ? change(one) : one)),
  )
}

export const register: Register = on => {
  /** Agent ids this mod is watching; cheap enough to test on every tool call. */
  const live = new Set<string>()
  /** Fleet slugs already written to `seen`, so a repeat offer writes nothing. */
  const noted = new Set<string>()
  let ticking = false

  on('session.start', async ($, e, next) => {
    // `auri` is the name; the two older spellings keep working so a habit
    // formed before the rename still lands.
    for (const name of ['auri', 'endor-cc', 'endor-command-center']) {
      await $.command.register({
        name,
        description: 'Open AURI, the Endor Labs security pane',
        argumentHint: '[fleet|runs|findings|next]',
      })
    }
    void $.ui.open({ id: PANE, title: 'AURI' })

    if (!ticking) {
      ticking = true
      // The pane animates only while an agent is actually working: the spinner,
      // the comet and the live pulse all read the clock, so one tick moves them
      // together. With nothing running this fires and does nothing, costing a
      // comparison — no redraw, no state read, no work for any other plugin.
      $.clock.every(140, () => {
        if (live.size > 0) {
          $.ui.invalidate('ui.render')
        }
      })
    }

    return next(e)
  })

  on('command.run', { command: ['auri', 'endor-cc', 'endor-command-center'] }, async ($, e) => {
    const wanted = e.args.trim().toLowerCase()
    const match = TABS.find(
      one =>
        one.id === wanted ||
        one.label.toLowerCase() === wanted ||
        one.label.toLowerCase().replace(/\s+/g, '') === wanted.replace(/\s+/g, ''),
    )
    if (match) {
      await update($, tab, () => match.id)
    }
    const placed = await $.ui.open({ id: PANE, title: 'AURI', focus: true })

    return {
      text: placed.isPlaced
        ? `AURI open on the ${match?.label ?? 'current'} tab.`
        : 'This surface does not place panes, so AURI has nothing to draw into.',
    }
  })

  // The roster the engine actually offers the model, so the pane can tell a
  // loaded agent from one the catalog knows but this session cannot dispatch.
  on('agent.offer', async ($, e, next) => {
    const slug = slugOf(e.agent)
    if (!noted.has(slug) && isEndorAgent(e.agent, e.provider?.plugin)) {
      noted.add(slug)
      await update($, seen, list =>
        list.includes(slug) ? list : [...list, slug],
      )
    }

    return next(e)
  }).catch((_$, e, next) => (next.called ? undefined : next(e)))

  on('agent.spawn', async ($, e, next) => {
    if (!isEndorAgent(e.subagentType, e.provider?.plugin)) {
      return next(e)
    }

    const startedAt = await $.clock.now()
    const started = await next(e)
    const id = started.agentId ?? e.tool_use_id
    const run: AgentRun = {
      id,
      type: e.subagentType,
      slug: slugOf(e.subagentType),
      task: e.description || e.prompt.slice(0, 120),
      startedAt,
      status: started.deny ? 'denied' : 'running',
      calls: 0,
      found: 0,
      summary: started.deny,
      endedAt: started.deny ? startedAt : undefined,
    }

    if (!started.deny) {
      live.add(id)
    }
    await update($, runs, list => [...list.filter(one => one.id !== id), run].slice(-40))
    await refresh($)

    return started
  }).catch((_$, e, next) => (next.called ? undefined : next(e)))

  on('tool.call', async ($, e, next) => {
    const watched = e.agentId !== undefined && live.has(e.agentId)
    const command = e.tool === 'Bash' ? e.command : undefined
    const endorish = isEndorTool(e.tool, command)

    if (!watched && !endorish) {
      return next(e)
    }

    if (watched && e.agentId) {
      const step = stepOf(e.tool, command)
      await touch($, e.agentId, one => ({
        ...one,
        calls: one.calls + 1,
        step,
      }))
    }

    const ran = await next(e)

    // Endor tool output is the firmest evidence available: read it directly
    // rather than waiting for the agent to paraphrase it.
    if (endorish && !ran.deny) {
      const body = textOf(ran)
      if (body.length > 0) {
        const fresh = harvest(body, e.agentId ?? e.tool, await $.clock.now())
        if (fresh.length > 0) {
          await update($, ledger, list => fold(list, fresh))
          await refresh($)
        }
      }
    }

    return ran
  }).catch((_$, e, next) => (next.called ? undefined : next(e)))

  on('turn.complete', async ($, e, next) => {
    const id = e.agentId
    if (id === undefined || !live.has(id)) {
      return next(e)
    }

    live.delete(id)
    const at = await $.clock.now()
    const fresh = harvest(e.answer, id, at)

    if (fresh.length > 0) {
      await update($, ledger, list => fold(list, fresh))
    }
    await touch($, id, one => ({
      ...one,
      status: e.reason === 'answer' ? 'done' : 'failed',
      endedAt: at,
      summary: gistOf(e.answer),
      found: one.found + fresh.length,
      step: undefined,
    }))

    const [runList, found] = await Promise.all([read($, runs), read($, ledger)])
    const done = runList.find(one => one.id === id)
    if (done) {
      $.ui.toast(
        `⬢ ${done.slug} ${done.status} in ${clockOf(at - done.startedAt)}` +
          (fresh.length > 0 ? ` · ${fresh.length} findings harvested` : ''),
      )
    }
    $.ui.status(statusOf(runList, found))

    return next(e)
  }).catch((_$, e, next) => (next.called ? undefined : next(e)))

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const table = $.ui.resolve(e)
    const { Box, Button, Text } = table
    // The banner is an Svg where the surface draws one. `'Svg' in table` is
    // not the test: the terminal's table answers to it and then draws nothing,
    // so the surface is named outright. Anything unnamed — a surface that
    // arrives after this was written — gets the text lockup, which every
    // surface can draw.
    const Svg = 'Svg' in table ? table.Svg : undefined
    const drawsSvg =
      e.surface === 'desktop' || e.surface === 'vscode' || e.surface === 'mobile'
    const width = Math.max(26, e.props.bodyColumns)
    const now = await $.clock.now()
    const [view, runList, found, seenList, picked] = await Promise.all([
      read($, tab),
      read($, runs),
      read($, ledger),
      read($, seen),
      read($, pick),
    ])

    const load = (text: string, note: string) => () => {
      void $.prompt.fill({ text, mode: 'replace' })
      $.ui.toast(`⬢ ${note} — press Enter to dispatch`)
    }

    /** One labelled line of a disclosed finding. */
    const detail = (label: string, value: string, tint?: string) => (
      <Box>
        <Text mono color={AURI.contextMute}>
          {`${NBSP.repeat(4)}${pad(label, 10)}`}
        </Text>
        <Text mono color={tint} wrap="wrap">
          {value}
        </Text>
      </Box>
    )

    const running = runList.filter(one => one.status === 'running')
    const counts: Record<Severity, number> = {
      critical: 0,
      high: 0,
      medium: 0,
      low: 0,
      unknown: 0,
    }
    for (const one of found) {
      counts[one.severity] += 1
    }
    const reachable = found.filter(one => one.reachable === 'reachable').length
    const potential = found.filter(one => one.reachable === 'potential').length
    const steps = proposalsFor(runList, found)
    // Green reads as "clear", which is wrong above a list of findings. The
    // Findings tab takes the colour of the worst severity it holds, and keeps
    // the intelligence green only when the surface really is clear.
    const worst = RAMP.find(level => counts[level] > 0)
    const hueOf = (id: TabId): string =>
      id === 'findings'
        ? worst === undefined
          ? AURI.intel
          : SEVERITY_COLOR[worst]
        : LAYER[id]
    const hue = hueOf(view)
    const packages = new Set(
      found.map(one => one.pkg).filter((one): one is string => Boolean(one)),
    ).size
    const state = {
      counts,
      reachable,
      potential,
      running: running.length,
      findings: found.length,
      dispatched: runList.length,
      loaded: seenList.length,
      packages,
      // What the code-context band lights from: a finding only carries a
      // reachability signal if something actually determined one.
      reachKnown: found.filter(one => one.reachable !== 'unknown').length,
    }
    // The body sits in a bordered card, which costs two columns of border and
    // two of padding; everything inside is measured against what is left.
    const inner = Math.max(16, width - 4)

    // Every rule is mono: `bodyColumns` is measured in the surface's code
    // font, so a divider drawn in the proportional face would not reach the
    // column it was sized against. That mismatch is what made them ragged.
    const divider = (glyph: string, color: string) => (
      <Text mono color={color}>
        {glyph.repeat(Math.max(4, width))}
      </Text>
    )

    const banner = drawsSvg && Svg ? (
      <Svg
        source={bannerSvg(state)}
        alt={bannerAlt(state)}
        isInteractive
      />
    ) : (
      <Box justifyContent="space-between">
        <Box gap={1}>
          {/* A Greek capital lambda: the slide's A has no crossbar. */}
          <Text color={AURI.paper} bold>
            ΛURI
          </Text>
          <Text color={AURI.intelMute} size="caption">
            from Endor Labs
          </Text>
        </Box>
        <Text color={running.length > 0 ? AURI.intelLit : AURI.intelMute}>
          {running.length > 0
            ? `${pulseAt(now) ? '●' : '◌'} SCANNING`
            : '◌ IDLE'}
        </Text>
      </Box>
    )

    const meter = (
      <Box flexDirection="column" gap={1}>
        <Box gap={1}>
          <Text inverse bold mono color={AURI.pill} size="heading">
            {` ${found.length} FINDINGS `}
          </Text>
          <Text
            inverse
            bold
            mono
            color={reachable > 0 ? SEVERITY_COLOR.critical : AURI.contextMute}
            size="heading"
          >
            {` ${reachable} REACHABLE `}
          </Text>
          {running.length > 0 && (
            <Text inverse bold mono color={AURI.agent} size="heading">
              {` ${running.length} RUNNING `}
            </Text>
          )}
        </Box>
        <Box>
          {meterOf(counts, width).map(band => (
            <Text mono color={band.color}>
              {band.glyph}
            </Text>
          ))}
        </Box>
        <Box gap={2}>
          <Text color={potential > 0 ? REACH_COLOR.potential : AURI.intelMute}>
            ◐ {potential} potential
          </Text>
          <Text color={AURI.contextMute}>
            {found.length - reachable - potential} no signal
          </Text>
          {RAMP.filter(level => counts[level] > 0).map(level => (
            <Text color={SEVERITY_COLOR[level]} tabular>
              {counts[level]} {SHORT[level]}
            </Text>
          ))}
        </Box>
      </Box>
    )

    const countOf = (id: TabId): number =>
      id === 'runs'
        ? runList.length
        : id === 'findings'
          ? found.length
          : id === 'next'
            ? steps.length
            : 0

    /**
     * The selected tab is its label in its own colour, bold, on a dark wash,
     * with a marker — the colour is on the word, never a filled box behind it.
     *
     * There is no per-tab rail. The engine draws each Button's hotkey chip
     * ahead of the label, at a width this module neither sets nor can measure,
     * so a rail sized from the label alone could never line up with the chip
     * above it. The card's own top border, in the active tab's colour, is the
     * strip's baseline instead, and it aligns by construction.
     */
    const tabs = (
      <Box>
        {TABS.map(one => {
          const isOn = one.id === view
          const count = countOf(one.id)
          const tint = hueOf(one.id)

          return (
            <Button
              key={`tab-${one.id}`}
              plain
              hotkey={one.hotkey}
              onPress={() => update($, tab, () => one.id)}
            >
              <Text
                mono
                bold={isOn}
                backgroundColor={isOn ? AURI.wash : undefined}
                color={isOn ? tint : AURI.contextMute}
              >
                {`${NBSP}${isOn ? '▸ ' : ''}${one.label.toUpperCase()}${
                  count > 0 ? ` ${count}` : ''
                }${NBSP}`}
              </Text>
              <Text mono>{NBSP}</Text>
            </Button>
          )
        })}
      </Box>
    )

    const fleetBody = (
      <Box flexDirection="column" gap={1}>
        {FLEET.flatMap((one, i) => {
          const opensGroup = FLEET[i - 1]?.group !== one.group
          const ready = seenList.includes(one.slug)
          const used = runList.some(each => each.slug === one.slug)
          const rail = used ? AURI.agentLit : ready ? AURI.agent : AURI.agentDim

          const row = (
            <Box
              key={`fleet-box-${one.slug}`}
              hover={{ backgroundColor: AURI.wash }}
            >
              <Button
                key={`fleet-${one.slug}`}
                plain
                hotkey={one.hotkey}
                onPress={load(one.ask, one.name)}
              >
                <Text mono color={rail}>
                  {used ? '▐' : '▌'}
                </Text>
                <Text mono>{`${NBSP}${pad(cut(one.name, 24), 26)}`}</Text>
                <Text mono color={AURI.contextMute}>
                  {cut(one.blurb, Math.max(8, inner - 32))}
                </Text>
              </Button>
            </Box>
          )

          return opensGroup
            ? [
                <Box key={`fleet-head-${one.group}`} gap={1} marginTop={i === 0 ? 0 : 1}>
                  <Text mono color={AURI.agent}>
                    {RULE.accent.repeat(2)}
                  </Text>
                  <Text color={AURI.agent} size="caption" weight="semibold">
                    {one.group.toUpperCase()}
                  </Text>
                </Box>,
                row,
              ]
            : [row]
        })}
      </Box>
    )

    const runsBody = (
      <Box flexDirection="column" gap={1}>
        {runList.length === 0 ? (
          <Box flexDirection="column" gap={1}>
            <Text color={AURI.intelMute}>◇ nothing dispatched yet</Text>
            <Text color={AURI.contextMute}>
              Press 1 for the fleet, then a letter to load that agent's prompt.
            </Text>
          </Box>
        ) : (
          [...runList]
            .sort(
              (a, b) =>
                Number(b.status === 'running') - Number(a.status === 'running') ||
                b.startedAt - a.startedAt,
            )
            .slice(0, 8)
            .map(one => {
              const isLive = one.status === 'running'
              const isOk = one.status === 'done'
              const sweep = sweepAt(now, Math.min(18, Math.max(6, width - 34)))

              return (
                <Box
                  key={`run-${one.id}`}
                  flexDirection="column"
                  gap={0}
                  hover={{ backgroundColor: AURI.wash }}
                >
                  <Box gap={1}>
                    <Text
                      color={
                        isLive
                          ? AURI.agentLit
                          : isOk
                            ? AURI.agent
                            : SEVERITY_COLOR.critical
                      }
                      bold
                      mono
                    >
                      {isLive ? spinnerAt(now) : isOk ? '✓' : '✗'}
                    </Text>
                    <Text mono bold={isLive} color={isLive ? AURI.agentLit : undefined}>
                      {cut(one.slug, 24)}
                    </Text>
                    <Text mono color={AURI.intelMute} tabular>
                      {clockOf((one.endedAt ?? now) - one.startedAt)}
                    </Text>
                    <Text color={AURI.contextMute} tabular>
                      {one.calls} calls
                    </Text>
                    {one.found > 0 && (
                      <Text inverse bold mono color={AURI.intel}>
                        {` ${one.found} found `}
                      </Text>
                    )}
                  </Box>
                  {isLive ? (
                    <Box>
                      <Text mono color={AURI.agentDim}>
                        {`${NBSP}${NBSP}${sweep.before}`}
                      </Text>
                      <Text mono color={AURI.agentLit}>
                        {sweep.comet}
                      </Text>
                      <Text mono color={AURI.agentDim}>
                        {sweep.after}
                      </Text>
                      {/* The lookup is code context, so it takes the blue. */}
                      <Text mono color={AURI.context}>
                        {` ${cut(one.step ?? 'working', 26)}`}
                      </Text>
                    </Box>
                  ) : (
                    <Text color={AURI.contextMute}>
                      {`${NBSP}${NBSP}`}
                      {cut(one.summary ?? one.task, Math.max(10, inner - 2))}
                    </Text>
                  )}
                </Box>
              )
            })
        )}
      </Box>
    )

    const findingsBody = (
      <Box flexDirection="column" gap={1}>
        {found.length === 0 ? (
          <Box flexDirection="column" gap={1}>
            <Text color={AURI.intel}>◇ surface clear in this session</Text>
            <Text color={AURI.contextMute}>
              Findings are read out of Endor agent answers and Endor tool output
              as they arrive. Dispatch the findings browser to fill this.
            </Text>
          </Box>
        ) : (
          [...found]
            .sort(byPriority)
            .slice(0, 13)
            .map(one => {
              const isOpen = one.id === picked
              const from = runList.find(each => each.id === one.source)
              const agent = agentFor(one.kind)

              return (
                <Box
                  key={`find-box-${one.id}`}
                  flexDirection="column"
                  gap={0}
                  hover={{ backgroundColor: AURI.wash }}
                >
                  <Button
                    key={`find-${one.id}`}
                    plain
                    // A press discloses the finding; dispatching is its own
                    // action inside, so a stray press cannot overwrite what
                    // is already in the composer.
                    onPress={() =>
                      update($, pick, held => (held === one.id ? null : one.id))
                    }
                  >
                    <Text mono color={isOpen ? AURI.paper : AURI.contextMute}>
                      {isOpen ? '▾ ' : '▸ '}
                    </Text>
                    <Text mono color={SEVERITY_COLOR[one.severity]} bold>
                      {'▌'}
                    </Text>
                    <Text mono bold color={SEVERITY_COLOR[one.severity]}>
                      {` ${pad(SEVERITY_TAG[one.severity], 4)} `}
                    </Text>
                    <Text mono color={REACH_COLOR[one.reachable]} bold>
                      {`${REACH_GLYPH[one.reachable]} `}
                    </Text>
                    <Text mono bold={isOpen}>
                      {pad(cut(nameOf(one), 20), 22)}
                    </Text>
                    <Text mono color={AURI.context}>
                      {cut(one.pkg ?? one.kind, Math.max(8, inner - 36))}
                    </Text>
                    <Text color={AURI.contextDim} size="caption">
                      {one.dependency ? ` ${one.dependency}` : ''}
                    </Text>
                  </Button>
                  {isOpen && (
                    <Box flexDirection="column" gap={0} marginBottom={1}>
                      {detail(
                        'severity',
                        `${one.severity} · ${REACH_WORD[one.reachable]}`,
                        SEVERITY_COLOR[one.severity],
                      )}
                      {detail(
                        'package',
                        one.pkg
                          ? `${one.pkg}${one.dependency ? ` (${one.dependency})` : ''}`
                          : 'none named',
                        AURI.context,
                      )}
                      {detail('category', one.kind)}
                      {detail(
                        'harvested',
                        `${from ? from.slug : one.source} · ${agoOf(now - one.at)}`,
                      )}
                      {one.note !== undefined && detail('evidence', one.note)}
                      <Box marginTop={1}>
                        <Button
                          key={`ask-${one.id}`}
                          plain
                          variant="primary"
                          onPress={load(
                            askAbout(one),
                            `${agent} · ${nameOf(one)}`,
                          )}
                        >
                          <Text mono color={AURI.agentLit} bold>
                            {`${NBSP.repeat(4)}▶ ask ${agent}`}
                          </Text>
                        </Button>
                      </Box>
                    </Box>
                  )}
                </Box>
              )
            })
        )}
        {found.length > 13 && (
          <Text color={AURI.intel} size="caption">
            …{found.length - 13} more, by priority
          </Text>
        )}
      </Box>
    )

    const nextBody = (
      <Box flexDirection="column" gap={1}>
        {steps.map((one, i) => (
          <Box
            key={`step-box-${one.key}`}
            flexDirection="column"
            gap={0}
            hover={{ backgroundColor: AURI.wash }}
          >
            <Button
              key={`step-${one.key}`}
              plain
              hotkey={String(i + 5)}
              onPress={load(one.ask, one.label)}
            >
              <Text color={i === 0 ? AURI.agentLit : AURI.agent} bold={i === 0}>
                {i === 0 ? '▶' : '▸'}
              </Text>
              <Text bold={i === 0}>
                {` ${cut(one.label, Math.max(10, inner - 6))}`}
              </Text>
            </Button>
            <Text color={AURI.contextMute}>
              {NBSP.repeat(3)}
              {cut(one.why, Math.max(10, inner - 3))}
            </Text>
          </Box>
        ))}
      </Box>
    )

    const body =
      view === 'fleet'
        ? fleetBody
        : view === 'runs'
          ? runsBody
          : view === 'findings'
            ? findingsBody
            : nextBody

    const hint =
      view === 'fleet'
        ? 'a–k loads an agent’s prompt · 1–4 switch tabs'
        : view === 'runs'
          ? 'live while agents work · step shows the current lookup'
          : view === 'findings'
            ? 'press a finding to open it · then ask the agent that can answer it'
            : '5–9 loads a step · ranked by the evidence gathered here'

    return (
      <Box flexDirection="column" gap={1}>
        {banner}
        {meter}
        {tabs}
        {/* Each tab's body is a card in its own layer's hue, as the slide's
            sections are. */}
        <Box borderStyle="round" borderColor={hue} paddingX={1} paddingY={1}>
          {body}
        </Box>
        <Box flexDirection="column">
          {divider(RULE.light, AURI.intelDim)}
          <Text color={hue} size="caption">
            {cut(hint, Math.max(20, width))}
          </Text>
          <Text color={AURI.contextMute} size="caption">
            {cut(
              'parsed from this session’s agent output, not a fresh scan',
              Math.max(20, width),
            )}
          </Text>
        </Box>
      </Box>
    )
  })
}
