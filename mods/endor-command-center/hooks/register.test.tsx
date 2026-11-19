import { expect, test } from 'claude-code/testing'

import {
  AURI,
  LAYER,
  TABS,
  SEVERITY_COLOR,
  bannerSvg,
  meterOf,
  spinnerAt,
  sweepAt,
} from './look'
import {
  FLEET,
  agentFor,
  byPriority,
  fold,
  harvest,
  harvestTable,
  isEndorAgent,
  proposalsFor,
  stepOf,
} from './fleet'

const PANE_PROPS = {
  plugin: 'endor-command-center',
  component: 'Pane',
  requestId: 'endor-command-center',
  props: {
    title: 'Endor',
    isFocused: true,
    bodyColumns: 64,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

const SURFACES = ['terminal', 'desktop', 'vscode', 'mobile'] as const

/** The envelope the engine fills in around an Agent call. */
const SPAWN = {
  tool_use_id: 'call-1',
  provider: { plugin: 'ai-plugins', tier: 'user' },
  parentModel: 'claude-opus-5',
  background: false,
  fork: false,
} as const

/** An answer in the shape an Endor findings run actually produces. */
const ANSWER = [
  '## Findings for this repository',
  '',
  '| Severity | Finding | Package | Reachability | Dependency |',
  '| critical | CVE-2024-11111 | lodash@4.17.20 | reachable | direct |',
  '| critical | CVE-2024-22222 | tar@6.1.0 | not reachable | transitive |',
  '| high | GHSA-aaaa-bbbb-cccc | express@4.18.1 | reachable | direct |',
  '',
  'The malicious package evil-pkg@1.0.0 was flagged as malware.',
].join('\n')


/** Verbatim rows from a real `endorctl scan --quick-scan` run. */
const SCAN_TABLE = [
  '+----------------+-----------------------------+-------------+-------------+',
  '|    SEVERITY    |         DESCRIPTION         | ATTRIBUTES  | REMEDIATION |',
  '+----------------+-----------------------------+-------------+-------------+',
  '| Medium         | License risk                | Transitive, | Review      |',
  '| Recommendation | for dependency              | Normal,     | details     |',
  '|                | httpcore@1.0.9:             | Potentially | to          |',
  '|                | License information         | Reachable   | decide      |',
  '|                | from package manager        | Dependency  | what        |',
  '|                | LicenseRef-BSD-License      |             | to do       |',
  '|                | is different from the       |             | next.       |',
  '|                | licenses discovered         |             |             |',
  '|                | in the source code          |             |             |',
  '|                | BSD-3-Clause.               |             |             |',
  '+----------------+-----------------------------+-------------+-------------+',
  '| Medium         | cursor-sdk@main             | Direct,     | No          |',
  '| Recommendation | directly                    | Normal,     | remediation |',
  '|                | depends on                  | Potentially | guidance    |',
  '|                | cursor-sdk@1.0.40,          | Reachable   | available.  |',
  '|                | but the version             | Dependency  |             |',
  '|                | is not pinned.              |             |             |',
  '+----------------+-----------------------------+-------------+-------------+',
  '| Medium         | endor-labs-agent-kit@2.2.3  | Direct,     | No          |',
  '| Recommendation | directly depends on         | Test        | remediation |',
  '|                | pytest@9.1.1, but the       |             | guidance    |',
  '|                | version is not pinned.      |             | available.  |',
  '+----------------+-----------------------------+-------------+-------------+',
].join('\n')


/** Verbatim from what the findings-browser agent wrote back. */
const AGENT_TABLE = [
  '| # | Severity | Reachability | Package | Direct / transitive | Category | CVE / GHSA | Manifest |',
  '|---|---|---|---|---|---|---|---|',
  '| 1 | Medium | Potentially reachable (dependency-level) | `pypi://cursor-sdk@1.0.40` | Direct (of `cursor-sdk@main`) | Dependency recommendation: Unpinned Direct Dependencies | None | `cursor-sdk/requirements.txt` |',
  '| 2 | Medium | Potentially reachable (dependency-level) | `pypi://httpcore@1.0.9` | Transitive (via `cursor-sdk@1.0.40`) | License risk: Endor flags a mismatch | None | `cursor-sdk/requirements.txt` |',
  '| 3 | Medium | Potentially reachable (dependency-level) | `pypi://pyyaml@6.0.3` | Direct (of `endor-labs-agent-kit@2.2.3`) | Dependency recommendation: Unpinned Direct Dependencies | None | `pyproject.toml` |',
  '| 4 | Medium | Unknown. No reachability tag was returned. | `pypi://pytest@9.1.1` | Direct (of `endor-labs-agent-kit@2.2.3`), tagged test-only | Dependency recommendation: Unpinned Direct Dependencies | None | `pyproject.toml` |',
].join('\n')

test('the fleet draws on every surface', async ($, on) => {
  let tick = 0
  on('clock.now', () => ({ value: (tick += 1000) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...PANE_PROPS, surface })

    // The banner is feature-detected: an Svg where the surface draws one, and
    // a text lockup on the terminal, which has none.
    if (surface === 'terminal') {
      // A Greek capital lambda, not a Latin A: the slide's mark has no crossbar.
      expect(await ui.find({ type: 'Text', text: /ΛURI/ })).toBeDefined()
      expect(
        await ui.find({ type: 'Text', text: /from Endor Labs/ }),
      ).toBeDefined()
    } else {
      const banner = await ui.find({ type: 'Svg' })
      expect(banner).toBeDefined()
      // The alt carries the same state the drawing does.
      expect(String(banner?.props.alt)).toContain('AURI from Endor Labs')
    }

    expect(await ui.find({ key: 'fleet-findings-browser' })).toBeDefined()
    expect(await ui.find({ key: 'fleet-malware-responder' })).toBeDefined()
    // The counts are metric pills now, in the slide's solid-badge style.
    expect(
      await ui.find({ type: 'Text', text: /0 FINDINGS/ }),
    ).toBeDefined()
    expect(
      await ui.find({ type: 'Text', text: /0 REACHABLE/ }),
    ).toBeDefined()

    await ui.unmount()
  }
})

test('a dispatched Endor agent becomes a run, and its answer becomes findings', async ($, on) => {
  let tick = 0
  on('clock.now', () => ({ value: (tick += 1000) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'agent-1' }))
  on('turn.complete', () => ({ text: '' }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.agent.spawn({
    ...SPAWN,
    subagentType: 'ai-plugins:findings-browser',
    description: 'browse findings',
    prompt: 'list the findings',
  })

  const running = await $.ui.mount({ ...PANE_PROPS, surface: 'desktop' })
  await running.press({ key: 'tab-runs' })
  expect(await running.find({ type: 'Text', text: /findings-browser/ })).toBeDefined()
  await running.unmount()

  await $.turn.complete({
    answer: ANSWER,
    agentId: 'agent-1',
    turnId: 'turn-1',
    durationMs: 1200,
    isAborted: false,
    reason: 'answer',
  })

  // The severity strip, the findings rows and the proposals all have to draw
  // wherever the person has the pane, so each surface sees the loaded state.
  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...PANE_PROPS, surface })

    expect(await ui.find({ type: 'Text', text: /3 crit/ })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /2 REACHABLE/ })).toBeDefined()

    await ui.press({ key: 'tab-findings' })
    expect(await ui.find({ key: 'find-CVE-2024-11111' })).toBeDefined()
    expect(await ui.find({ key: 'find-GHSA-AAAA-BBBB-CCCC' })).toBeDefined()
    expect(await ui.find({ type: 'Text', text: /lodash@4\.17\.20/ })).toBeDefined()

    // The Next tab proposes work off the evidence, not off a fixed script.
    await ui.press({ key: 'tab-next' })
    expect(await ui.find({ type: 'Text', text: /malware signal/ })).toBeDefined()
    // Posture is not proposed unless the evidence names the pipeline.
    expect(await ui.find({ key: 'step-posture' })).toBeUndefined()

    await ui.press({ key: 'tab-fleet' })
    await ui.unmount()
  }
})

test('an agent from outside the fleet is left alone', async ($, on) => {
  let tick = 0
  on('clock.now', () => ({ value: (tick += 1000) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'agent-9' }))

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.agent.spawn({
    ...SPAWN,
    tool_use_id: 'call-9',
    provider: { plugin: 'engine', tier: 'core' },
    subagentType: 'Explore',
    description: 'look around',
    prompt: 'find the config',
  })

  const ui = await $.ui.mount({ ...PANE_PROPS, surface: 'desktop' })
  await ui.press({ key: 'tab-runs' })
  expect(
    await ui.find({ type: 'Text', text: /nothing dispatched yet/ }),
  ).toBeDefined()
  await ui.unmount()
})

test('findings read severity, reachability, package and dependency', () => {
  const found = harvest(ANSWER, 'run-1', 0)
  const first = [...found].sort(byPriority)[0]

  expect(first?.id).toBe('CVE-2024-11111')
  expect(first?.severity).toBe('critical')
  expect(first?.reachable).toBe('reachable')
  expect(first?.pkg).toBe('lodash@4.17.20')
  expect(first?.dependency).toBe('direct')

  const unreachable = found.find(one => one.id === 'CVE-2024-22222')
  expect(unreachable?.reachable).toBe('unreachable')
  expect(unreachable?.dependency).toBe('transitive')

  const malware = found.find(one => one.kind === 'malware')
  expect(malware?.pkg).toBe('evil-pkg@1.0.0')
})

test('critical unreachable outranks high reachable, and reachability breaks ties', () => {
  const found = [...harvest(ANSWER, 'run-1', 0)].sort(byPriority)
  const ids = found.map(one => one.id)

  expect(ids.indexOf('CVE-2024-11111')).toBeLessThan(ids.indexOf('CVE-2024-22222'))
  expect(ids.indexOf('CVE-2024-22222')).toBeLessThan(
    ids.indexOf('GHSA-AAAA-BBBB-CCCC'),
  )
})

test('a table row keeps its own severity and reachability', () => {
  const found = harvest(ANSWER, 'run-1', 0)
  // The row above this one is critical and not reachable; neither leaks in.
  const ghsa = found.find(one => one.id === 'GHSA-AAAA-BBBB-CCCC')

  expect(ghsa?.severity).toBe('high')
  expect(ghsa?.reachable).toBe('reachable')
  expect(ghsa?.pkg).toBe('express@4.18.1')
})

test('malware with no severity stated is treated as critical', () => {
  const malware = harvest(ANSWER, 'run-1', 0).find(one => one.kind === 'malware')

  expect(malware?.severity).toBe('critical')
  expect(malware?.reachable).toBe('unknown')
})


test("endorctl's own table yields findings that carry no CVE", () => {
  const found = harvestTable(SCAN_TABLE, 'scan', 0)

  expect(found.length).toBe(3)

  const license = found.find(one => one.kind === 'license')
  expect(license?.label).toBe('license risk')
  // The subject is the dependency the risk is about, not the first package named.
  expect(license?.pkg).toBe('httpcore@1.0.9')
  expect(license?.dependency).toBe('transitive')
  expect(license?.severity).toBe('medium')
  // `Potentially Reachable` is never reported as reachable.
  expect(license?.reachable).toBe('potential')
})

test('an unpinned dependency is keyed by the package it is about', () => {
  const found = harvestTable(SCAN_TABLE, 'scan', 0)
  const unpinned = found.filter(one => one.label === 'unpinned version')

  expect(unpinned.length).toBe(2)
  expect(unpinned.map(one => one.pkg).sort()).toEqual([
    'cursor-sdk@1.0.40',
    'pytest@9.1.1',
  ])
  expect(found.map(one => one.id).sort()).toEqual([
    'license:httpcore@1.0.9',
    'unpinned:cursor-sdk@1.0.40',
    'unpinned:pytest@9.1.1',
  ])
  // Keys are stable, so a second scan folds rather than piles up.
  expect(harvestTable(SCAN_TABLE, 'scan-2', 1).map(one => one.id).sort()).toEqual(
    found.map(one => one.id).sort(),
  )
})

test('a finding is routed to the agent that can answer for it', () => {
  const found = harvestTable(SCAN_TABLE, 'scan', 0)
  const license = found.find(one => one.kind === 'license')

  expect(agentFor(license?.kind ?? 'other')).toBe('dependency-reviewer')
  expect(agentFor('vuln')).toBe('vulnerability-explainer')
  expect(agentFor('malware')).toBe('malware-responder')
  expect(agentFor('sast')).toBe('ai-sast-remediation')
})

test('table rows and prose in one answer are read once each', () => {
  const mixed = `Here is what the scan found.\n\n${SCAN_TABLE}\n\nSeparately, CVE-2024-33333 is critical and reachable in redis@7.0.0.`
  const found = harvest(mixed, 'run-1', 0)

  expect(found.length).toBe(4)
  const cve = found.find(one => one.id === 'CVE-2024-33333')
  expect(cve?.severity).toBe('critical')
  expect(cve?.reachable).toBe('reachable')
  expect(found.filter(one => one.label === 'unpinned version').length).toBe(2)
})


test("an agent's own markdown table is read, columns named its way", () => {
  const found = harvestTable(AGENT_TABLE, 'agent-1', 0)

  expect(found.length).toBe(4)
  expect(found.every(one => one.severity === 'medium')).toBe(true)
  expect(found.map(one => one.pkg).sort()).toEqual([
    'cursor-sdk@1.0.40',
    'httpcore@1.0.9',
    'pytest@9.1.1',
    'pyyaml@6.0.3',
  ])
})

test('"No reachability tag was returned" is unknown, not unreachable', () => {
  const found = harvestTable(AGENT_TABLE, 'agent-1', 0)
  const pytest = found.find(one => one.pkg === 'pytest@9.1.1')
  const cursor = found.find(one => one.pkg === 'cursor-sdk@1.0.40')

  expect(pytest?.reachable).toBe('unknown')
  expect(cursor?.reachable).toBe('potential')
  // The prose form has to behave the same way.
  expect(
    harvest('No reachability tag was returned for CVE-2024-44444.', 'x', 0)[0]
      ?.reachable,
  ).toBe('unknown')
})

test('the agent table and the endorctl table agree, so a re-read folds', () => {
  const fromScan = harvestTable(SCAN_TABLE, 'scan', 0)
  const fromAgent = harvestTable(AGENT_TABLE, 'agent-1', 1)
  const shared = fromScan
    .map(one => one.id)
    .filter(id => fromAgent.some(each => each.id === id))

  // Three of the four overlap; the scan table in this fixture omits pyyaml.
  expect(shared.sort()).toEqual([
    'license:httpcore@1.0.9',
    'unpinned:cursor-sdk@1.0.40',
    'unpinned:pytest@9.1.1',
  ])
  expect(fold(fromScan, fromAgent).length).toBe(4)
})

test('transitive and direct are read from the column that states them', () => {
  const found = harvestTable(AGENT_TABLE, 'agent-1', 0)

  expect(found.find(one => one.pkg === 'httpcore@1.0.9')?.dependency).toBe(
    'transitive',
  )
  expect(found.find(one => one.pkg === 'pyyaml@6.0.3')?.dependency).toBe('direct')
  expect(found.find(one => one.pkg === 'httpcore@1.0.9')?.kind).toBe('license')
  expect(found.find(one => one.pkg === 'pyyaml@6.0.3')?.kind).toBe('other')
})


test('a running agent animates, and a finished one holds still', async ($, on) => {
  let tick = 0
  // Further than one sweep step, since the motion is deliberately unhurried.
  on('clock.now', () => ({ value: (tick += 400) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'agent-1' }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.agent.spawn({
    ...SPAWN,
    subagentType: 'ai-plugins:findings-browser',
    description: 'browse findings',
    prompt: 'list',
  })

  const ui = await $.ui.mount({ ...PANE_PROPS, surface: 'terminal' })
  await ui.press({ key: 'tab-runs' })
  const first = (await ui.findAll({ type: 'Text' })).map(one => one.text).join('|')
  await ui.press({ key: 'tab-runs' })
  const second = (await ui.findAll({ type: 'Text' })).map(one => one.text).join('|')

  // The clock moved between the two draws, so the spinner and comet moved too.
  expect(first).not.toBe(second)
  await ui.unmount()
})

test('the spinner and the sweep are driven by the clock alone', () => {
  expect(spinnerAt(0)).not.toBe(spinnerAt(640))
  expect(spinnerAt(0)).toBe(spinnerAt(0))

  const start = sweepAt(0, 10)
  const later = sweepAt(2400, 10)
  expect(start.before.length).not.toBe(later.before.length)
  // The track is always the width asked for, however far along the comet is.
  for (const at of [0, 300, 700, 1500, 4000]) {
    const sweep = sweepAt(at, 10)
    const drawn = sweep.before.length + sweep.comet.length + sweep.after.length
    expect(drawn).toBe(10)
  }
})

test('the threat meter keeps a lone critical visible among many lows', () => {
  const bands = meterOf(
    { critical: 1, high: 0, medium: 0, low: 200, unknown: 0 },
    40,
  )
  const crit = bands.find(one => one.key === 'critical')

  expect(crit).toBeDefined()
  expect(crit?.glyph.length).toBeGreaterThanOrEqual(1)
  expect(bands.reduce((sum, one) => sum + one.glyph.length, 0)).toBe(40)
})

test('severity reads as density, not colour alone', () => {
  const heavy = meterOf({ critical: 4, high: 0, medium: 0, low: 0, unknown: 0 }, 20)
  const light = meterOf({ critical: 0, high: 0, medium: 4, low: 0, unknown: 0 }, 20)

  expect(heavy[0]?.glyph.startsWith('█')).toBe(true)
  expect(light[0]?.glyph.startsWith('▓')).toBe(true)
  expect(heavy[0]?.glyph).not.toBe(light[0]?.glyph)
})

test('an empty surface still draws a full-width track', () => {
  const bands = meterOf(
    { critical: 0, high: 0, medium: 0, low: 0, unknown: 0 },
    32,
  )

  expect(bands.length).toBe(1)
  expect(bands[0]?.glyph.length).toBe(32)
})

test('each tab is drawn in its own layer of the slide', () => {
  // Agents are the purple workspace; findings are the green intelligence layer.
  expect(LAYER.fleet).toBe(AURI.agent)
  expect(LAYER.runs).toBe(AURI.agent)
  expect(LAYER.next).toBe(AURI.agent)
  expect(LAYER.findings).toBe(AURI.intel)
})

const rgb = (hex: string): [number, number, number] => {
  const n = Number.parseInt(hex.slice(1), 16)

  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

/** Warm means the red channel actually dominates — white and grey do not. */
const isWarm = (hex: string): boolean => {
  const [r, g, b] = rgb(hex)

  return r > g + 24 && r > b + 24
}

/** How far along the yellow-to-red ramp a colour sits. */
const redness = (hex: string): number => {
  const [r, g] = rgb(hex)

  return r - g
}

test('severity is a ramp, each step redder than the last', () => {
  const ladder = (['low', 'medium', 'high', 'critical'] as const).map(level =>
    redness(SEVERITY_COLOR[level]),
  )

  for (let i = 1; i < ladder.length; i += 1) {
    expect(ladder[i]).toBeGreaterThan(ladder[i - 1] ?? 0)
  }
  // Yellow through orange to deep red: every step of the ramp is warm.
  for (const level of ['low', 'medium', 'high', 'critical'] as const) {
    expect(isWarm(SEVERITY_COLOR[level])).toBe(true)
  }
  // Unknown sits outside the ramp: an absence of information, not a low score.
  expect(isWarm(SEVERITY_COLOR.unknown)).toBe(false)
  // And nothing in the layer palette competes with it.
  for (const hue of Object.values(AURI)) {
    expect(isWarm(hue)).toBe(false)
  }
})

test('the banner stack is lit by what the session established', () => {
  const dark = bannerSvg({
    counts: { critical: 0, high: 0, medium: 0, low: 0, unknown: 0 },
    reachable: 0, potential: 0, running: 0, findings: 0,
    dispatched: 0, loaded: 0, packages: 0, reachKnown: 0,
  })
  const lit = bannerSvg({
    counts: { critical: 2, high: 1, medium: 0, low: 0, unknown: 0 },
    reachable: 2, potential: 1, running: 1, findings: 3,
    dispatched: 2, loaded: 11, packages: 3, reachKnown: 3,
  })

  for (const band of ['AGENTS', 'CODE CONTEXT', 'THREAT INTEL']) {
    expect(dark).toContain(band)
    expect(lit).toContain(band)
  }
  // The wordmark is drawn, not typeset: five strokes, no crossbar on the A.
  expect((lit.match(/<path /g) ?? []).length).toBe(5)
  // A session that established nothing lights fewer cells than one that did.
  // A lit cell is filled in its layer's hue; an unlit one in the dim.
  const on = (svg: string) =>
    [AURI.agent, AURI.context, AURI.intel].reduce(
      (sum, hue) =>
        sum + (svg.match(new RegExp(`<rect [^>]*fill="${hue}"`, 'g')) ?? []).length,
      0,
    )
  expect(on(dark)).toBe(0)
  expect(on(lit)).toBeGreaterThan(0)
  expect(on(dark)).toBeLessThan(on(lit))
})

test('every band fits inside the banner, so nothing is ever cropped', () => {
  const svg = bannerSvg({
    counts: { critical: 2, high: 1, medium: 1, low: 0, unknown: 0 },
    reachable: 2, potential: 1, running: 1, findings: 4,
    dispatched: 3, loaded: 11, packages: 4, reachKnown: 3,
  })
  const height = Number((svg.match(/viewBox="0 0 1000 (\d+)"/) ?? [])[1])
  // Found by what the band says, not by where it sits: a layout change should
  // be re-measured by this test, not slip past it.
  const baselines = [
    ...svg.matchAll(
      /<text [^>]*\by="(\d+(?:\.\d+)?)"[^>]*>(?:AGENTS|CODE CONTEXT|THREAT INTEL)</g,
    ),
  ].map(m => Number(m[1]))
  const tracks = [
    ...svg.matchAll(/<rect [^>]*\by="(\d+(?:\.\d+)?)"[^>]*height="(\d+)"[^>]*rx="2.5"/g),
  ].map(m => Number(m[1]) + Number(m[2]))

  expect(baselines.length).toBe(3)
  expect(tracks.length).toBe(48)
  // The earlier version fixed a height and used `slice`, which cropped the
  // third band off the bottom on any pane wider than the viewBox.
  expect(svg).toContain('preserveAspectRatio="xMidYMid meet"')
  expect(svg).not.toContain('slice')
  for (const y of [...baselines, ...tracks]) {
    expect(y).toBeLessThan(height)
  }
})

test('CI/CD posture is proposed only when the evidence names the pipeline', () => {
  const quiet = proposalsFor(
    [],
    harvest(ANSWER, 'run-1', 0),
  )
  expect(quiet.some(one => one.key === 'posture')).toBe(false)

  const pipeline = proposalsFor(
    [],
    harvest(
      '| critical | CVE-2024-55555 | actions/checkout@3.0.0 | reachable | direct | a GitHub Action workflow step |',
      'run-1',
      0,
    ),
  )
  expect(pipeline.some(one => one.key === 'posture')).toBe(true)
})

test('the Findings tab wears the worst severity it holds', async ($, on) => {
  let tick = 0
  on('clock.now', () => ({ value: (tick += 700) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'a1' }))
  on('turn.complete', () => ({ text: '' }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE_PROPS, surface: 'desktop' })
  await ui.press({ key: 'tab-findings' })

  const chip = async () => {
    const all = await ui.findAll({ type: 'Text' })

    return all.find(one => one.text.includes('▸') && one.text.includes('FINDINGS'))
  }

  // Clear: the intelligence green is the only time green is right here.
  expect((await chip())?.props.color).toBe(AURI.intel)

  for (const [level, pkg] of [
    ['low', 'six@1.0.0'],
    ['medium', 'click@8.0.0'],
    ['high', 'flask@2.0.0'],
    ['critical', 'redis@7.0.0'],
  ] as const) {
    await $.agent.spawn({
      ...SPAWN,
      tool_use_id: `c-${level}`,
      subagentType: 'ai-plugins:findings-browser',
      description: 'browse',
      prompt: 'list',
    })
    await $.turn.complete({
      answer: `| Severity | Finding | Package |\n| ${level} | CVE-2026-9 | ${pkg} |`,
      agentId: 'a1',
      turnId: `t-${level}`,
      durationMs: 1,
      isAborted: false,
      reason: 'answer',
    })
    expect((await chip())?.props.color).toBe(SEVERITY_COLOR[level])
  }

  // The colour is on the word; the chip never becomes a filled light box.
  expect((await chip())?.props.backgroundColor).toBe(AURI.wash)
  await ui.unmount()
})

test('a finding opens to its context, and dispatch is its own action', async ($, on) => {
  let tick = 0
  const filled: string[] = []
  on('clock.now', () => ({ value: (tick += 700) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'agent-1' }))
  on('turn.complete', () => ({ text: '' }))
  // `prompt.fill` is an event, so the hook answers with its own result.
  on('prompt.fill', (_, e) => {
    filled.push(e.text)

    return { isFilled: true }
  })
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.agent.spawn({
    ...SPAWN,
    subagentType: 'ai-plugins:findings-browser',
    description: 'browse findings',
    prompt: 'list',
  })
  await $.turn.complete({
    answer: AGENT_TABLE,
    agentId: 'agent-1',
    turnId: 't1',
    durationMs: 1,
    isAborted: false,
    reason: 'answer',
  })

  const ui = await $.ui.mount({ ...PANE_PROPS, surface: 'desktop' })
  await ui.press({ key: 'tab-findings' })

  const id = 'license:httpcore@1.0.9'
  // Closed: no detail, and nothing has touched the composer.
  expect(await ui.find({ key: `ask-${id}` })).toBeUndefined()
  expect(filled.length).toBe(0)

  await ui.press({ key: `find-${id}` })

  // Open: the context is there, including the evidence it was read from.
  expect(await ui.find({ type: 'Text', text: /potentially reachable/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /httpcore@1\.0\.9 \(transitive\)/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /findings-browser/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /evidence/ })).toBeDefined()
  // Disclosing still does not dispatch.
  expect(filled.length).toBe(0)

  // The action inside does, and routes by kind.
  await ui.press({ key: `ask-${id}` })
  expect(filled.length).toBe(1)
  expect(filled[0]).toContain('dependency-reviewer')

  // Pressing the row again closes it.
  await ui.press({ key: `find-${id}` })
  expect(await ui.find({ key: `ask-${id}` })).toBeUndefined()
  await ui.unmount()
})

test('only one finding is open at a time', async ($, on) => {
  let tick = 0
  on('clock.now', () => ({ value: (tick += 700) }))
  on('clock.every', () => ({ value: undefined }))
  on('ui.status', () => ({ value: undefined }))
  on('ui.toast', () => ({ value: undefined }))
  on('command.register', (_, e) => ({ value: { command: e.name } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 'agent-1' }))
  on('turn.complete', () => ({ text: '' }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>engine</Text>
  })

  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await $.agent.spawn({
    ...SPAWN,
    subagentType: 'ai-plugins:findings-browser',
    description: 'browse findings',
    prompt: 'list',
  })
  await $.turn.complete({
    answer: AGENT_TABLE,
    agentId: 'agent-1',
    turnId: 't1',
    durationMs: 1,
    isAborted: false,
    reason: 'answer',
  })

  const ui = await $.ui.mount({ ...PANE_PROPS, surface: 'desktop' })
  await ui.press({ key: 'tab-findings' })
  await ui.press({ key: 'find-license:httpcore@1.0.9' })
  await ui.press({ key: 'find-unpinned:pyyaml@6.0.3' })

  expect(await ui.find({ key: 'ask-license:httpcore@1.0.9' })).toBeUndefined()
  expect(await ui.find({ key: 'ask-unpinned:pyyaml@6.0.3' })).toBeDefined()
  await ui.unmount()
})

test('the tabs are named as they read on screen', () => {
  expect(TABS.map(one => one.label)).toEqual([
    'Agents',
    'Runs',
    'Findings',
    'Next Steps',
  ])
  // The ids are stored state and element keys, so they do not follow a rename.
  expect(TABS.map(one => one.id)).toEqual(['fleet', 'runs', 'findings', 'next'])
})

test('agent types and evidence calls are recognized by name', () => {
  expect(isEndorAgent('ai-plugins:findings-browser')).toBe(true)
  expect(isEndorAgent('endor-sca-remediation-agent')).toBe(true)
  expect(isEndorAgent('Explore')).toBe(false)
  expect(stepOf('Bash', 'endorctl agent api --agent-id findings-browser')).toBe(
    'endorctl agent api',
  )
  expect(stepOf('mcp__endor__check_dependency_for_risks')).toBe(
    'check_dependency_for_risks',
  )
})

test('every dispatch states the authorization boundary itself', () => {
  // Agent Kit 2.2.4 took this clause out of the agents' own prompts, so a
  // dispatch that inherited it now carries nothing against an Endor write.
  // Each prompt states it, either as a flat prohibition or behind approval.
  const unguarded = FLEET.filter(
    one => !(/dismiss findings/i.test(one.ask) && /polic/i.test(one.ask)),
  ).map(one => one.slug)
  expect(unguarded).toEqual([])
})

test("the kit's current plugin id is recognized, not only the legacy one", () => {
  // `ai-plugins` is the legacy id as of 2.2.4; the kit ships as
  // `endor-labs-agent-kit`, and both dispatch the same eleven agents.
  expect(isEndorAgent('endor-labs-agent-kit:findings-browser')).toBe(true)
  expect(isEndorAgent('ai-plugins:findings-browser')).toBe(true)
  expect(FLEET).toHaveLength(11)
})
