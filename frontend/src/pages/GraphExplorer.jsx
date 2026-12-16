import { useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Minus, Plus, RotateCcw, Search } from 'lucide-react'
import GRAPH from '@data/knowledge/graph.json'
import { POEM_BY_ID } from '../data/poems'
import Badge from '../components/ui/Badge'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import Reveal from '../components/motion/Reveal'
import useAppStore from '../store/useAppStore'

const TYPE_META = {
  tinai: { color: '#b45309', ring: '#f59e0b', ta: 'திணை', en: 'Tiṇai' },
  poem: { color: '#4f46e5', ring: '#818cf8', ta: 'பாடல்', en: 'Poem' },
  poet: { color: '#059669', ring: '#34d399', ta: 'புலவர்', en: 'Poet' },
  karu: { color: '#e11d48', ring: '#fb7185', ta: 'கருப்பொருள்', en: 'Karu-poruḷ' },
  artifact: { color: '#0d9488', ring: '#5eead4', ta: 'கலைப்பொருள்', en: 'Artifact term' },
  entity: { color: '#7c3aed', ring: '#c4b5fd', ta: 'களச்சொல்', en: 'Entity' },
}

const GRAPH_W = 1000
const GRAPH_H = 760
const GRAPH_CX = GRAPH_W / 2
const GRAPH_CY = GRAPH_H / 2
const FOCUS_R = 62

const REL_LABEL = {
  HAS_TINAI: { ta: 'இதில் அமைந்தது', en: 'is set in' },
  WROTE_IN: { ta: 'இதில் பாடியது', en: 'wrote in' },
  COMPOSED: { ta: 'இயற்றியது', en: 'composed' },
  ATTESTS: { ta: 'சான்றளிக்கிறது', en: 'attests' },
  MENTIONS: { ta: 'குறிப்பிடுகிறது', en: 'mentions' },
}

const TINAI_LABELS = {
  kurinji: { ta: 'குறிஞ்சி', en: 'Kurinji' },
  mullai: { ta: 'முல்லை', en: 'Mullai' },
  marutam: { ta: 'மருதம்', en: 'Marutam' },
  neytal: { ta: 'நெய்தல்', en: 'Neytal' },
  palai: { ta: 'பாலை', en: 'Palai' },
  unknown: { ta: 'வகைப்படுத்தாத', en: 'Unclassified' },
}

function relLabel(rel, language) {
  return REL_LABEL[rel]?.[language] || rel
}

function nodeLabel(node, language = 'en') {
  if (!node) return ''
  if (node.type === 'tinai' && node.tinai) {
    return TINAI_LABELS[node.tinai]?.[language] || node.label
  }
  if (node.type === 'poem') {
    const p = POEM_BY_ID[node.id.replace('poem:', '')]
    return p ? (language === 'ta' ? p.ta : p.en) : node.label
  }
  const parts = node.label.split(' · ')
  return language === 'ta' ? parts[0] : (parts.slice(1).join(' · ') || parts[0])
}

function shortLabel(node, language = 'en') {
  if (!node) return ''
  if (node.type === 'tinai' && node.tinai) {
    return TINAI_LABELS[node.tinai]?.[language] || node.label
  }
  if (node.type === 'poem') {
    const p = POEM_BY_ID[node.id.replace('poem:', '')]
    return p ? (language === 'ta' ? p.ta : p.en) : node.label
  }
  const parts = node.label.split(' · ')
  return language === 'ta' ? parts[0] : (parts.slice(1).join(' · ') || parts[0])
}

export default function GraphExplorer({ embedded = false }) {
  const language = useAppStore((s) => s.language)
  const L = (ta, en) => (language === 'ta' ? ta : en)
  const { nodeById, adjacency } = useMemo(() => {
    const nodeById = Object.fromEntries(GRAPH.nodes.map((n) => [n.id, n]))
    const adjacency = Object.fromEntries(GRAPH.nodes.map((n) => [n.id, []]))
    for (const e of GRAPH.edges) {
      if (adjacency[e.source]) adjacency[e.source].push({ ...e, other: e.target })
      if (adjacency[e.target]) adjacency[e.target].push({ ...e, other: e.source })
    }
    return { nodeById, adjacency }
  }, [])

  const [searchParams, setSearchParams] = useSearchParams()
  const focusId = searchParams.get('focus') || 'tinai:kurinji'
  const [typeFilter, setTypeFilter] = useState(null)
  const [depth, setDepth] = useState(1)
  const [hover, setHover] = useState(null)
  const [search, setSearch] = useState('')
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const drag = useRef(null)

  function setFocusId(nextFocusId) {
    const next = new URLSearchParams(searchParams)
    next.set('focus', nextFocusId)
    setSearchParams(next, { replace: true })
    setHover(null)
  }

  const focus = nodeById[focusId]

  const neighbours = useMemo(() => {
    const seen = new Map()
    const queue = [{ id: focusId, level: 0, parent: null, rel: null, weight: 0 }]
    while (queue.length) {
      const current = queue.shift()
      if (current.level >= depth) continue
      for (const edge of adjacency[current.id] || []) {
        const node = nodeById[edge.other]
        if (!node) continue
        if (typeFilter && node.type !== typeFilter && node.id !== focusId) continue
        const key = node.id
        const candidate = {
          node,
          level: current.level + 1,
          parent: current.id,
          rel: edge.rel,
          weight: edge.weight,
        }
        const prev = seen.get(key)
        if (!prev || candidate.weight > prev.weight) seen.set(key, candidate)
        if (!prev) queue.push({ id: node.id, level: candidate.level, parent: node.id })
      }
    }
    return [...seen.values()]
      .sort((a, b) => a.level - b.level || b.weight - a.weight)
      .slice(0, depth === 1 ? 32 : 70)
  }, [focusId, typeFilter, depth, adjacency, nodeById])

  const maxW = Math.max(1, ...neighbours.map((n) => n.weight))
  const focusR = FOCUS_R

  const { placed, clusters, offset } = useMemo(() => {
    const maxWeight = Math.max(1, ...neighbours.map((n) => n.weight))
    const radiusOf = (item) => {
      const t = Math.sqrt(item.weight / maxWeight)
      return item.level === 1 ? 15 + t * 33 : 9 + t * 14
    }
    // group by type, biggest groups first
    const groups = {}
    for (const item of neighbours) (groups[item.node.type] ||= []).push(item)
    const order = Object.entries(groups).sort((a, b) => b[1].length - a[1].length)
    const area = (list) => list.reduce((s, it) => s + radiusOf(it) ** 2, 0)
    const total = order.reduce((s, [, list]) => s + area(list), 0) || 1

    const done = [{ x: GRAPH_CX, y: GRAPH_CY, r: focusR }]
    const out = []
    const clusterOut = []
    let angleCursor = -Math.PI / 2
    for (const [type, list] of order) {
      const share = area(list) / total
      const span = share * Math.PI * 2
      const angle = order.length === 1 ? -Math.PI / 2 : angleCursor + span / 2
      angleCursor += span
      const clusterR = Math.sqrt(area(list)) * 1.1
      const dist = focusR + 26 + clusterR * 0.85
      const ax = GRAPH_CX + Math.cos(angle) * dist
      const ay = GRAPH_CY + Math.sin(angle) * dist
      const members = []
      for (const item of [...list].sort((a, b) => radiusOf(b) - radiusOf(a))) {
        const r = radiusOf(item)
        let x = ax
        let y = ay
        // golden-angle spiral search from the anchor for the first free spot
        for (let i = 0; i < 4000; i++) {
          const rr = Math.sqrt(i) * 4.2
          const th = i * 2.399963
          x = ax + Math.cos(th) * rr
          y = ay + Math.sin(th) * rr
          if (done.every((d) => Math.hypot(d.x - x, d.y - y) >= d.r + r + 3)) break
        }
        done.push({ x, y, r })
        const p = { ...item, x, y, r }
        out.push(p)
        members.push(p)
      }
      // enclosing halo (centroid + furthest edge)
      const cx = members.reduce((s, m) => s + m.x, 0) / members.length
      const cy = members.reduce((s, m) => s + m.y, 0) / members.length
      const hr = Math.max(...members.map((m) => Math.hypot(m.x - cx, m.y - cy) + m.r)) + 10
      clusterOut.push({ type, cx, cy, r: hr, count: members.length, angle })
    }
    const xs = clusterOut.flatMap((c) => [c.cx - c.r, c.cx + c.r]).concat([GRAPH_CX - focusR, GRAPH_CX + focusR])
    const ys = clusterOut.flatMap((c) => [c.cy - c.r, c.cy + c.r]).concat([GRAPH_CY - focusR, GRAPH_CY + focusR])
    const offset = {
      x: GRAPH_CX - (Math.min(...xs) + Math.max(...xs)) / 2,
      y: GRAPH_CY - (Math.min(...ys) + Math.max(...ys)) / 2,
    }
    return { placed: out, clusters: clusterOut, offset }
  }, [neighbours, focusR])

  const placedById = useMemo(
    () => Object.fromEntries(placed.map((item) => [item.node.id, item])),
    [placed]
  )

  const grouped = useMemo(() => {
    const groups = {}
    for (const item of neighbours) {
      if (!groups[item.node.type]) groups[item.node.type] = []
      groups[item.node.type].push(item)
    }
    return groups
  }, [neighbours])

  const focusMeta = TYPE_META[focus?.type] || TYPE_META.tinai
  const types = GRAPH.meta.nodeTypes || Object.keys(TYPE_META)
  const tinaiNodes = GRAPH.nodes.filter((node) => node.type === 'tinai' && node.tinai !== 'unknown')

  function deepLink(node) {
    if (!node) return null
    if (node.type === 'poem') return `/book/${node.id.replace('poem:', '')}`
    if (node.type === 'tinai') return `/world?tinai=${node.id.replace('tinai:', '')}`
    if (node.type === 'artifact') return `/artifacts/${node.id.replace('artifact:', '')}`
    if (node.type === 'poet' || node.type === 'karu' || node.type === 'entity') return '/world#research'
    return null
  }

  function submitSearch(event) {
    event.preventDefault()
    const q = search.trim().toLowerCase()
    if (!q) return
    const found = GRAPH.nodes.find((node) =>
      nodeLabel(node, language).toLowerCase().includes(q) || shortLabel(node, language).toLowerCase().includes(q)
    )
    if (found) setFocusId(found.id)
  }

  function onPointerDown(event) {
    drag.current = { x: event.clientX, y: event.clientY, panX: pan.x, panY: pan.y }
    event.currentTarget.setPointerCapture?.(event.pointerId)
  }

  function onPointerMove(event) {
    if (!drag.current) return
    setPan({
      x: drag.current.panX + (event.clientX - drag.current.x),
      y: drag.current.panY + (event.clientY - drag.current.y),
    })
  }

  function endDrag() {
    drag.current = null
  }

  return (
    <div className={embedded ? 'w-full space-y-4' : 'mx-auto max-w-6xl space-y-8 px-4 py-12 sm:px-6 md:py-16'}>
      {!embedded && (
        <Reveal y={-16}>
          <header className="mx-auto max-w-3xl space-y-3 text-center">
            <Badge variant="accent" size="sm">பிணைப்பு வரைபடம்</Badge>
            <h1 className="text-4xl font-extrabold text-primary sm:text-6xl">Connections Graph</h1>
            <p className="text-base leading-relaxed text-muted sm:text-lg">
              <strong className="text-primary">{GRAPH.meta.nodes}</strong> nodes and{' '}
              <strong className="text-primary">{GRAPH.meta.edges}</strong> relationships mined from{' '}
              {GRAPH.meta.records.toLocaleString()} records. Explore tiṇai, poems, poets, karu,
              artifact terms and corpus entities.
            </p>
          </header>
        </Reveal>
      )}

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line bg-surface p-2">
        <span className="px-1 text-[10px] font-semibold uppercase tracking-wide text-faint">Tiṇai</span>
        {tinaiNodes.map((node) => {
          const active = focusId === node.id
          return (
            <button
              key={node.id}
              type="button"
              onClick={() => setFocusId(node.id)}
              className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                active ? 'border-accent bg-accent/15 text-accent' : 'border-line text-muted hover:border-accent'
              }`}
              title={node.label}
            >
              {TINAI_LABELS[node.tinai]?.[language] || node.label}
              <span className="ml-1 font-mono text-[9px] opacity-70">{node.weight}</span>
            </button>
          )
        })}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button
          onClick={() => setTypeFilter(null)}
          className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
            !typeFilter ? 'border-accent bg-accent text-on-accent' : 'border-line text-muted hover:border-accent'
          }`}
        >
          {L('அனைத்தும்', 'All')}
        </button>
        {types.map((type) => {
          const meta = TYPE_META[type] || TYPE_META.karu
          return (
            <button
              key={type}
              onClick={() => setTypeFilter((current) => (current === type ? null : type))}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                typeFilter === type
                  ? 'border-line-strong bg-surface-alt text-primary'
                  : 'border-line text-muted hover:border-accent'
              }`}
            >
              <span className="h-2 w-2 rounded-full" style={{ background: meta.color }} />
              {language === 'ta' ? meta.ta : meta.en}
            </button>
          )
        })}
        <div className="ml-auto flex items-center gap-1 rounded-full border border-line p-0.5">
          {[1, 2].map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => setDepth(value)}
              className={`rounded-full px-2.5 py-1 text-[11px] font-medium ${
                depth === value ? 'bg-primary text-page' : 'text-muted hover:text-primary'
              }`}
            >
              {value}{L(' அடுக்கு', '-hop')}
            </button>
          ))}
        </div>
      </div>

      <div className="grid items-start gap-5 lg:grid-cols-[1fr_300px]">
        <Card variant="flat" className="overflow-hidden border-line p-2">
          <div className="mb-2 flex flex-wrap items-center gap-2 px-1">
            <form onSubmit={submitSearch} className="relative min-w-[12rem] flex-1">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder={L("முனையைத் தேடு…", "Search a node…")}
                className="min-h-[36px] w-full rounded-full border border-line bg-surface-alt/60 pl-8 pr-3 text-xs text-primary placeholder:text-faint focus:border-accent focus:outline-none"
              />
            </form>
            <div className="flex items-center gap-1">
              <button type="button" onClick={() => setZoom((z) => Math.max(0.5, z - 0.15))} className="flex h-8 w-8 items-center justify-center rounded-full border border-line text-muted hover:text-primary" aria-label="Zoom out"><Minus size={13} /></button>
              <button type="button" onClick={() => setZoom((z) => Math.min(2.5, z + 0.15))} className="flex h-8 w-8 items-center justify-center rounded-full border border-line text-muted hover:text-primary" aria-label="Zoom in"><Plus size={13} /></button>
              <button type="button" onClick={() => { setZoom(1); setPan({ x: 0, y: 0 }) }} className="flex h-8 w-8 items-center justify-center rounded-full border border-line text-muted hover:text-primary" aria-label="Reset view"><RotateCcw size={13} /></button>
            </div>
          </div>

          <svg
            viewBox={`0 0 ${GRAPH_W} ${GRAPH_H}`}
            className="bubble-graph h-auto w-full touch-none select-none rounded-2xl"
            role="img"
            aria-label="Knowledge graph visualization"
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={endDrag}
            onPointerLeave={endDrag}
            onWheel={(event) => {
              event.preventDefault()
              setZoom((z) => Math.max(0.5, Math.min(2.5, z + (event.deltaY > 0 ? -0.08 : 0.08))))
            }}
          >
            <defs>
              {Object.entries(TYPE_META).map(([type, meta]) => (
                <radialGradient key={type} id={`bub-${type}`} cx="35%" cy="30%" r="75%">
                  <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
                  <stop offset="22%" stopColor={meta.ring} stopOpacity="0.95" />
                  <stop offset="100%" stopColor={meta.color} stopOpacity="1" />
                </radialGradient>
              ))}
              <radialGradient id="bub-gloss" cx="50%" cy="0%" r="70%">
                <stop offset="0%" stopColor="#fff" stopOpacity="0.55" />
                <stop offset="100%" stopColor="#fff" stopOpacity="0" />
              </radialGradient>
              <filter id="bub-shadow" x="-50%" y="-50%" width="200%" height="200%">
                <feDropShadow dx="0" dy="4" stdDeviation="5" floodColor="#1f1305" floodOpacity="0.22" />
              </filter>
            </defs>

            <g style={{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`, transformOrigin: '0 0' }}>
            <g transform={`translate(${offset.x} ${offset.y})`}>
              {/* cluster halos */}
              {clusters.map((c) => {
                const meta = TYPE_META[c.type] || TYPE_META.karu
                return (
                  <g key={`halo-${c.type}`} className="bubble-halo">
                    <circle cx={c.cx} cy={c.cy} r={c.r} fill={meta.color} fillOpacity="0.06" stroke={meta.color} strokeOpacity="0.28" strokeDasharray="3 6" />
                  </g>
                )
              })}

              {/* threads: only shown for the hovered bubble */}
              {hover && placedById[hover] && (() => {
                const item = placedById[hover]
                const parent = item.parent === focusId ? null : placedById[item.parent]
                const x1 = parent ? parent.x : GRAPH_CX
                const y1 = parent ? parent.y : GRAPH_CY
                const mx = (x1 + item.x) / 2 + (item.y - y1) * 0.15
                const my = (y1 + item.y) / 2 - (item.x - x1) * 0.15
                return (
                  <path
                    d={`M${x1},${y1} Q${mx},${my} ${item.x},${item.y}`}
                    fill="none"
                    stroke={TYPE_META[item.node.type]?.color || '#999'}
                    strokeOpacity="0.6"
                    strokeWidth={1.5 + Math.sqrt(item.weight / maxW) * 3}
                    strokeLinecap="round"
                    className="bubble-thread"
                  />
                )
              })()}

              {placed.map((item, index) => {
                const { r } = item
                const dim = hover && hover !== item.node.id
                const label = shortLabel(item.node, language)
                const maxChars = Math.max(3, Math.floor((r * 2 - 8) / 6.2))
                const showInside = r >= 20
                return (
                  <g
                    key={item.node.id}
                    style={{ transform: `translate(${item.x}px, ${item.y}px)`, animationDelay: `${index * 18}ms` }}
                    className="bubble-node cursor-pointer"
                    opacity={dim ? 0.35 : 1}
                    onClick={(event) => {
                      event.stopPropagation()
                      setFocusId(item.node.id)
                    }}
                    onPointerDown={(event) => event.stopPropagation()}
                    onMouseEnter={() => setHover(item.node.id)}
                    onMouseLeave={() => setHover(null)}
                  >
                    <title>{`${nodeLabel(item.node, language)} — ${relLabel(item.rel, language)} · ${item.weight}`}</title>
                    <g className="bubble-body">
                      <circle r={r} fill={`url(#bub-${item.node.type})`} filter="url(#bub-shadow)" />
                      <ellipse cx={0} cy={-r * 0.45} rx={r * 0.62} ry={r * 0.38} fill="url(#bub-gloss)" />
                      {showInside && (
                        <>
                          <text y={r >= 30 ? -1 : 3} textAnchor="middle" fontSize={r >= 34 ? 12 : 10} fontWeight="700" fill="#fff" className="tamil pointer-events-none bubble-label">
                            {label.length > maxChars ? `${label.slice(0, maxChars - 1)}…` : label}
                          </text>
                          {r >= 30 && (
                            <text y={13} textAnchor="middle" fontSize="9" fill="#fff" fillOpacity="0.85" className="pointer-events-none font-mono">
                              {item.weight}
                            </text>
                          )}
                        </>
                      )}
                    </g>
                    {!showInside && hover === item.node.id && (
                      <g transform={`translate(0, ${-r - 16})`} className="pointer-events-none">
                        <rect x={-label.length * 3.6 - 10} y={-11} width={label.length * 7.2 + 20} height={22} rx={11} fill="#1c1917" fillOpacity="0.88" />
                        <text y={4} textAnchor="middle" fontSize="11" fill="#fff" className="tamil">{label}</text>
                      </g>
                    )}
                  </g>
                )
              })}

              {/* cluster pills on top */}
              {clusters.map((c) => {
                const meta = TYPE_META[c.type] || TYPE_META.karu
                const lx = c.cx + Math.cos(c.angle) * (c.r + 4)
                const ly = c.cy + Math.sin(c.angle) * (c.r + 4)
                return (
                  <g key={`pill-${c.type}`} className="bubble-halo pointer-events-none">
                    <g transform={`translate(${lx},${ly})`}>
                      {(() => {
                        const text = `${language === 'ta' ? meta.ta : meta.en} · ${c.count}`
                        const w = text.length * (language === 'ta' ? 8.2 : 6.6) + 30
                        return (
                          <>
                            <rect x={-w / 2} y={-12} width={w} height={24} rx={12} fill="var(--color-surface, #fff)" stroke={meta.color} strokeOpacity="0.45" />
                            <circle cx={-w / 2 + 13} cy={0} r={4} fill={meta.color} />
                            <text x={-w / 2 + 23} y={4} fontSize="11" fontWeight="600" fill={meta.color} className="tamil">{text}</text>
                          </>
                        )
                      })()}
                    </g>
                  </g>
                )
              })}

              <g transform={`translate(${GRAPH_CX},${GRAPH_CY})`} className="bubble-focus">
                <circle r={focusR + 14} fill={focusMeta.color} fillOpacity="0.12" className="bubble-pulse" />
                <circle r={focusR} fill={`url(#bub-${focus?.type || 'tinai'})`} filter="url(#bub-shadow)" stroke="#fff" strokeOpacity="0.7" strokeWidth="3" />
                <ellipse cx={0} cy={-focusR * 0.45} rx={focusR * 0.62} ry={focusR * 0.36} fill="url(#bub-gloss)" />
                <text textAnchor="middle" y="2" fontSize="16" fontWeight="800" fill="#fff" className="tamil pointer-events-none bubble-label">
                  {shortLabel(focus, language).slice(0, 14)}
                </text>
                <text textAnchor="middle" y="20" fontSize="10" fill="#fff" fillOpacity="0.85" className="pointer-events-none font-mono">
                  {(adjacency[focusId] || []).length} {L('இணைப்பு', 'links')}
                </text>
              </g>
            </g>
            </g>
          </svg>
          <p className="px-1 text-[10px] text-faint">
            {L('இழுத்து நகர்த்து · சுருக்க/விரிவாக்கு · முனையைத் தொடு', 'Drag to pan · scroll to zoom · click a node to focus')} · {neighbours.length} {L('இணைப்புகள்', 'connections')}
          </p>
        </Card>

        <aside className="space-y-4 lg:sticky lg:top-20">
          <Card variant="glass" className="space-y-2 border-accent/25 p-4">
            <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-faint">
              <span className="h-2 w-2 rounded-full" style={{ background: focusMeta.color }} />
              {focusMeta.label}
            </span>
            <h2 className="tamil text-lg font-bold leading-snug text-primary">{nodeLabel(focus, language)}</h2>
            <p className="text-[10px] font-mono text-muted">
              {(adjacency[focusId] || []).length} {L('நேரடி இணைப்புகள்', 'direct links')} · {focus?.weight || 0}
            </p>
            {deepLink(focus) && (
              <Link to={deepLink(focus)}>
                <Button size="sm" variant="outline" className="mt-1 w-full">
                  {L('திற', 'Open')} {focus?.type === 'poem' ? L('நூலகத்தில்', 'in Library') : focus?.type === 'artifact' ? L('கலைப்பொருள் படிப்பில்', 'in Artifact Reader') : L('சங்க உலகில்', 'in Sangam World')} →
                </Button>
              </Link>
            )}
          </Card>

          {Object.entries(grouped).map(([type, list]) => (
            <div key={type} className="space-y-1">
              <h3 className="flex items-center gap-1.5 px-1 text-[10px] font-semibold uppercase tracking-wide text-faint">
                <span className="h-2 w-2 rounded-full" style={{ background: TYPE_META[type]?.color || '#999' }} />
                {TYPE_META[type] ? (language === 'ta' ? TYPE_META[type].ta : TYPE_META[type].en) : type} ({list.length})
              </h3>
              <Card variant="default" className="max-h-60 space-y-0.5 overflow-y-auto p-1">
                {list.map((item) => (
                  <button
                    key={item.node.id}
                    type="button"
                    onClick={() => setFocusId(item.node.id)}
                    onMouseEnter={() => setHover(item.node.id)}
                    onMouseLeave={() => setHover(null)}
                    className="flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-left text-[11px] text-muted transition-colors hover:bg-surface-alt hover:text-primary"
                  >
                    <span className="tamil truncate font-medium">{shortLabel(item.node, language)}</span>
                    <span className="shrink-0 font-mono text-[9px] text-faint">{relLabel(item.rel, language)} {item.weight}</span>
                  </button>
                ))}
              </Card>
            </div>
          ))}
        </aside>
      </div>

      <p className="text-center text-[10px] text-faint">
        {GRAPH.meta.nodes} {L('முனைகள்', 'nodes')} · {GRAPH.meta.edges} {L('இணைப்புகள்', 'edges')} · {GRAPH.meta.records.toLocaleString()} {L('பதிவுகள்', 'records')} ·
        regenerated by <code>backend/python/knowledge/build_graph.py</code>
      </p>
    </div>
  )
}
