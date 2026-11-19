import type { Reach, Severity, TabId } from '../types'

/**
 * The palette, taken from the AURI vision slide. It is not one green on black:
 * it is three semantic layers, each with its own hue, over true black.
 *
 *   purple  the multi-agent workspace — agents, runs, the work they propose
 *   blue    the code context graph    — packages, manifests, reachability evidence
 *   green   threat intelligence       — findings, malware, the healthy state
 *
 * Red and amber appear nowhere on the slide, and that is exactly why severity
 * keeps them: on a canvas with no other warm colour, one red chip is the
 * loudest thing on screen. Medium and low are pulled back to neutrals so the
 * warmth is spent only where it means something.
 */
export const AURI = {
  /** Multi-agent workspace. */
  agent: '#9D8DF1',
  agentLit: '#C3B7FF',
  /** Secondary *text* in this layer: muted, but still legible on black. */
  agentMute: '#9087BE',
  /** Structure only — tracks, unlit cells, hairlines. Never text. */
  agentDim: '#4B4080',
  /** Code context graph. */
  context: '#6FA8DC',
  contextMute: '#7E9DB8',
  contextDim: '#31536F',
  /** Threat and vulnerability intelligence, and the brand accent. */
  intel: '#7CE495',
  intelLit: '#B6FFC6',
  intelMute: '#6FA886',
  intelDim: '#27694A',
  /** The solid badge green from the slide's metric pills. */
  pill: '#A8E6A3',
  /** True black, as the slide. */
  ink: '#000000',
  paper: '#FFFFFF',
  /** Hover wash and the banner's grid. */
  wash: '#0C1A12',
  grid: '#14301F',
} as const

/** The ids are stored state and element keys; only the labels are on screen. */
export const TABS: readonly { id: TabId; label: string; hotkey: string }[] = [
  { id: 'fleet', label: 'Agents', hotkey: '1' },
  { id: 'runs', label: 'Runs', hotkey: '2' },
  { id: 'findings', label: 'Findings', hotkey: '3' },
  { id: 'next', label: 'Next Steps', hotkey: '4' },
]

/** Which layer a tab belongs to, so the pane says where you are by hue. */
export const LAYER: Record<TabId, string> = {
  fleet: AURI.agent,
  runs: AURI.agent,
  findings: AURI.intel,
  next: AURI.agent,
}

/**
 * A ramp, not four unrelated colours: yellow, orange, red-orange, deep red.
 * Each step is redder than the last, so severity reads as a position on a
 * scale rather than as four things to memorise. `unknown` sits outside the
 * ramp in neutral, because it is an absence of information, not a low score.
 */
export const SEVERITY_COLOR: Record<Severity, string> = {
  critical: '#D81329',
  high: '#FF5A2D',
  medium: '#FF9F1C',
  low: '#FFD60A',
  unknown: '#8A9A93',
}

export const SEVERITY_TAG: Record<Severity, string> = {
  critical: 'CRIT',
  high: 'HIGH',
  medium: 'MED',
  low: 'LOW',
  unknown: '???',
}

export const REACH_GLYPH: Record<Reach, string> = {
  reachable: '◉',
  potential: '◐',
  unreachable: '○',
  unknown: '·',
}

/**
 * Reachability is the amplifier, coloured by how much it raises the stakes.
 * Unreachable takes the context blue: it is call-graph evidence, and evidence
 * that lowers the stakes should not read as a warning.
 */
export const REACH_COLOR: Record<Reach, string> = {
  reachable: '#D81329',
  // Orange, not the red-orange of `high`: a hedge should not read as a verdict.
  potential: '#FF9F1C',
  unreachable: AURI.contextDim,
  unknown: '#8A9A93',
}

export const REACH_WORD: Record<Reach, string> = {
  reachable: 'reachable',
  potential: 'potentially reachable',
  unreachable: 'unreachable',
  unknown: 'reachability unknown',
}

export type Counts = Record<Severity, number>

export type Band = { glyph: string; color: string; key: string }

const RAMP: readonly Severity[] = ['critical', 'high', 'medium', 'low', 'unknown']

/**
 * Density carries severity as well as hue does, so the bar still reads when
 * the colours are washed out, printed, or seen by someone who cannot separate
 * red from amber. A wall of medium looks lighter than a wall of critical.
 */
const DENSITY: Record<Severity, string> = {
  critical: '█',
  high: '█',
  medium: '▓',
  low: '▒',
  unknown: '▒',
}

/**
 * The threat-surface meter: one proportional bar of the whole finding set,
 * worst on the left. Every non-zero severity gets at least one cell, so a
 * lone critical among two hundred lows is still visible.
 */
export const meterOf = (counts: Counts, width: number): Band[] => {
  const room = Math.max(8, width)
  const total = RAMP.reduce((sum, one) => sum + counts[one], 0)

  if (total === 0) {
    return [{ glyph: '░'.repeat(room), color: AURI.intelDim, key: 'clear' }]
  }

  const bands: Band[] = []
  let used = 0

  for (const level of RAMP) {
    const count = counts[level]
    if (count === 0) {
      continue
    }
    const share = Math.max(1, Math.round((count / total) * room))
    const cells = Math.min(share, room - used)
    if (cells <= 0) {
      continue
    }
    bands.push({
      glyph: DENSITY[level].repeat(cells),
      color: SEVERITY_COLOR[level],
      key: level,
    })
    used += cells
  }

  if (used < room) {
    bands.push({
      glyph: '░'.repeat(room - used),
      color: AURI.intelDim,
      key: 'rest',
    })
  }

  return bands
}

const SPIN = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏'] as const

export const spinnerAt = (now: number): string =>
  SPIN[Math.floor(now / 160) % SPIN.length] ?? SPIN[0]

export const pulseAt = (now: number): boolean => Math.floor(now / 900) % 2 === 0

export type Sweep = { before: string; comet: string; after: string }

/**
 * A slow sweep along a track, for a run that is still going. It carries no
 * progress information and does not pretend to: an agent cannot say how far
 * through it is, so this says "working", not "63%". It is paced to be noticed
 * only when looked at.
 */
export const sweepAt = (now: number, width: number): Sweep => {
  const room = Math.max(6, width)
  const head = 3
  const span = room + head
  const at = Math.floor(now / 300) % span
  const before = Math.max(0, Math.min(room, at - head))
  const comet = Math.max(0, Math.min(head, at - before, room - before))

  return {
    before: '─'.repeat(before),
    comet: '━'.repeat(comet),
    after: '─'.repeat(Math.max(0, room - before - comet)),
  }
}

/**
 * Dividers are drawn from these, always in a `mono` Text: the pane's widths
 * come from the surface's code font, so a rule in the proportional face would
 * not meet the column it was measured against.
 */
export const RULE = { heavy: '━', light: '─', accent: '━' } as const

export const cut = (text: string, room: number): string =>
  text.length <= room ? text : `${text.slice(0, Math.max(1, room - 1))}…`

/**
 * Pads with non-breaking spaces. A desktop surface collapses runs of ordinary
 * spaces, so trailing-space columns ran together there however `mono` the text
 * was; these survive, and the terminal draws them as plain spaces.
 */
export const NBSP = '\u00A0'

export const pad = (text: string, room: number): string =>
  text.length >= room ? text : text + NBSP.repeat(room - text.length)

/** How long ago, in the coarsest unit that still says something. */
export const agoOf = (ms: number): string => {
  const seconds = Math.max(0, Math.round(ms / 1000))
  if (seconds < 45) {
    return 'just now'
  }
  const minutes = Math.round(seconds / 60)
  if (minutes < 60) {
    return `${minutes}m ago`
  }
  const hours = Math.round(minutes / 60)

  return hours < 24 ? `${hours}h ago` : `${Math.round(hours / 24)}d ago`
}

export const clockOf = (ms: number): string => {
  const total = Math.max(0, Math.round(ms / 1000))

  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
}

/**
 * AURI, drawn rather than typeset: the slide's A has no crossbar, and no font
 * this surface can rely on has that glyph. Thin strokes, wide tracking, white.
 * The terminal lockup uses a Greek capital lambda for the same shape.
 */
const wordmark = (
  x: number,
  y: number,
  color: string,
  scale = 1,
): string => {
  const u = (n: number) => Math.round(n * scale * 100) / 100
  const h = u(26)
  const r1 = u(9)
  const r2 = u(7)
  const strokes = [
    // Λ
    `M ${x} ${y + h} L ${x + u(11)} ${y} L ${x + u(22)} ${y + h}`,
    // U
    `M ${x + u(34)} ${y} L ${x + u(34)} ${y + u(17)} A ${r1} ${r1} 0 0 0 ${x + u(52)} ${y + u(17)} L ${x + u(52)} ${y}`,
    // R, stem and bowl
    `M ${x + u(64)} ${y + h} L ${x + u(64)} ${y} L ${x + u(75)} ${y} A ${r2} ${r2} 0 0 1 ${x + u(75)} ${y + u(14)} L ${x + u(64)} ${y + u(14)}`,
    // R, leg
    `M ${x + u(73)} ${y + u(14)} L ${x + u(84)} ${y + h}`,
    // I
    `M ${x + u(96)} ${y} L ${x + u(96)} ${y + h}`,
  ]

  return strokes
    .map(
      d =>
        `<path d="${d}" fill="none" stroke="${color}" stroke-width="${u(2)}" stroke-linecap="round" stroke-linejoin="round"/>`,
    )
    .join('')
}

/** One of the slide's three layer bands, lit in proportion to what is known. */
const layerBand = (
  y: number,
  label: string,
  detail: string,
  hue: string,
  mute: string,
  dim: string,
  lit: number,
): string => {
  const cells = 16
  const track = Array.from({ length: cells }, (_, i) => {
    const on = i < lit

    return `<rect x="${420 + i * 33}" y="${y - 11}" width="30" height="11" rx="2.5" fill="${on ? hue : dim}"/>`
  }).join('')

  return (
    `<text x="44" y="${y}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" font-weight="600" letter-spacing="2.2" fill="${hue}">${label}</text>` +
    `<text x="208" y="${y}" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" fill="${mute}">${detail}</text>` +
    track
  )
}

export type BannerState = {
  counts: Counts
  reachable: number
  potential: number
  running: number
  findings: number
  /** Runs dispatched in this session, of any status. */
  dispatched: number
  /** Agent types the engine has offered, of the eleven in the fleet. */
  loaded: number
  /** Distinct packages named by the harvested findings. */
  packages: number
  /** Findings carrying any reachability signal at all. */
  reachKnown: number
}

/**
 * The banner: the slide's own stack, alive. Three bands — agents, code
 * context, threat intelligence — each lit by what this session has actually
 * established. A dark band is information: no reachability evidence means the
 * context band stays dark, which says more than a sentence in a gaps list.
 *
 * The sweep is SMIL, so it runs in the surface's own sandboxed frame without
 * this module redrawing for it. It is slow and faint on purpose: a radar that
 * hurries reads as an alarm, and this one is on all day.
 */
export const bannerSvg = (state: BannerState): string => {
  const { counts, reachable, running, findings } = state
  const grid = Array.from(
    { length: 25 },
    (_, i) => `<line x1="${i * 40}" y1="0" x2="${i * 40}" y2="184" />`,
  ).join('')
  const status =
    running > 0
      ? `${running} AGENT${running === 1 ? '' : 'S'} RUNNING`
      : findings > 0
        ? `${findings} FINDING${findings === 1 ? '' : 'S'} ON SURFACE`
        : 'SURFACE CLEAR'

  return [
    // A flat viewBox with no fixed height: the drawing scales to the pane's
    // width and keeps its aspect, so nothing is cropped. `slice` cropped the
    // third band off the bottom whenever the pane was wider than 640.
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 184" width="100%" preserveAspectRatio="xMidYMid meet" role="img">`,
    `<defs>`,
    `<linearGradient id="auri-sweep" x1="0" y1="0" x2="1" y2="0">`,
    `<stop offset="0%" stop-color="${AURI.intel}" stop-opacity="0"/>`,
    `<stop offset="55%" stop-color="${AURI.intelLit}" stop-opacity="0.16"/>`,
    `<stop offset="100%" stop-color="${AURI.intel}" stop-opacity="0"/>`,
    `</linearGradient>`,
    `<clipPath id="auri-clip"><rect x="0" y="0" width="1000" height="184" rx="16"/></clipPath>`,
    `</defs>`,
    `<g clip-path="url(#auri-clip)">`,
    `<rect width="1000" height="184" fill="${AURI.ink}"/>`,
    `<g stroke="${AURI.grid}" stroke-opacity="0.5" stroke-width="1">${grid}</g>`,
    `<rect x="-340" y="0" width="340" height="184" fill="url(#auri-sweep)">`,
    `<animate attributeName="x" from="-340" to="1000" dur="${running > 0 ? '7s' : '16s'}" repeatCount="indefinite"/>`,
    `</rect>`,
    wordmark(44, 26, AURI.paper, 1.3),
    `<text x="192" y="58" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" letter-spacing="3" fill="${AURI.intelMute}">FROM ENDOR LABS</text>`,
    `<text x="956" y="46" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="12" letter-spacing="3" fill="${running > 0 ? AURI.intelLit : AURI.intel}">${status}</text>`,
    `<line x1="44" y1="78" x2="956" y2="78" stroke="${AURI.intelDim}" stroke-width="1"/>`,
    layerBand(
      104,
      'AGENTS',
      `${state.dispatched} run · ${state.loaded}/11 loaded`,
      AURI.agent,
      AURI.agentMute,
      AURI.agentDim,
      Math.min(16, state.dispatched + running),
    ),
    layerBand(
      134,
      'CODE CONTEXT',
      `${state.packages} pkg · ${state.reachKnown} with signal`,
      AURI.context,
      AURI.contextMute,
      AURI.contextDim,
      Math.min(16, state.reachKnown),
    ),
    layerBand(
      164,
      'THREAT INTEL',
      `${findings} found · ${counts.critical} crit · ${reachable} reach`,
      AURI.intel,
      AURI.intelMute,
      AURI.intelDim,
      Math.min(16, findings),
    ),
    `</g>`,
    `<rect x="0.5" y="0.5" width="999" height="183" rx="16" fill="none" stroke="${AURI.intelDim}"/>`,
    `</svg>`,
  ].join('')
}

/** What the banner says, for a surface that cannot draw it. */
export const bannerAlt = (state: BannerState): string =>
  `AURI from Endor Labs. ${state.findings} findings on surface: ` +
  `${state.counts.critical} critical, ${state.counts.high} high, ` +
  `${state.counts.medium} medium, ${state.counts.low} low. ` +
  `${state.reachable} reachable, ${state.potential} potentially reachable. ` +
  `${state.dispatched} agents dispatched, ${state.running} running. ` +
  `${state.packages} packages, ${state.reachKnown} carrying a reachability signal.`
