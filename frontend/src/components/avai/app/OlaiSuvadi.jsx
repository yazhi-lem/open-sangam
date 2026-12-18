/**
 * The ஓலைச் சுவடி an அவை leaves behind: its leaves on the page, and the same
 * leaves as one image to save or share. Built on this device from the journal
 * entry (data/olaiSuvadi.js); the image is drawn by data/olaiSuvadiImage.js.
 */
import { useMemo, useState } from 'react'
import { Download, Share2 } from 'lucide-react'
import { COPY, COUNCIL, STAGE_LABELS, verseLabel } from '../../../data/avaiCouncil'
import { buildSuvadi, suvadiFileName } from '../../../data/olaiSuvadi'
import { Emblem } from './parts'

const T = COPY.suvadi

const NAMES = Object.fromEntries(Object.entries(COUNCIL).map(([id, m]) => [id, m.name]))

function suvadiOf(entry) {
  return buildSuvadi(entry, {
    names: NAMES,
    verseLabel,
    labels: {
      title: T.title,
      summary: STAGE_LABELS.summary,
      verses: COPY.discuss.citedAll,
      question: T.question,
      silent: T.silent,
      maker: `${COPY.appName} · ${COPY.home}`,
      colophon: T.colophon,
    },
  })
}

function Leaf({ leaf }) {
  return (
    <li className="av-olai-leaf" data-kind={leaf.kind} data-muted={leaf.muted ? 'true' : undefined}>
      <span className="av-olai-margin" aria-hidden="true">
        <span className="av-olai-num">{leaf.numeral}</span>
        <span className="av-olai-hole" />
      </span>
      <div className="av-olai-text">
        {leaf.kind === 'title' ? (
          <>
            <p className="av-olai-title">{leaf.heading}</p>
            <p className="av-olai-topic">{leaf.text}</p>
            <p className="av-olai-meta">{[leaf.date, (leaf.council || []).join(' · ')].filter(Boolean).join('  ·  ')}</p>
          </>
        ) : (
          <>
            {leaf.heading && (
              <p className="av-olai-head">
                {leaf.pulavar && <Emblem id={leaf.pulavar} size="sm" />}
                {leaf.heading}
              </p>
            )}
            {leaf.kind === 'verses' ? <p>{(leaf.verses || []).join('  ·  ')}</p> : <p>{leaf.text}</p>}
          </>
        )}
      </div>
      <span className="av-olai-margin" aria-hidden="true">
        <span className="av-olai-hole" />
      </span>
    </li>
  )
}

export default function OlaiSuvadi({ entry }) {
  const suvadi = useMemo(() => suvadiOf(entry), [entry])
  const [state, setState] = useState('idle') // idle | drawing | failed
  if (!suvadi) return null

  const canShare =
    typeof navigator !== 'undefined' && typeof navigator.canShare === 'function' && typeof File !== 'undefined'

  const makeFile = async () => {
    setState('drawing')
    try {
      // The canvas code is only needed when a reader asks for the image.
      const { suvadiBlob } = await import('../../../data/olaiSuvadiImage')
      const blob = await suvadiBlob(suvadi)
      if (!blob) throw new Error('empty image')
      setState('idle')
      return blob
    } catch {
      setState('failed')
      return null
    }
  }

  const download = async () => {
    const blob = await makeFile()
    if (!blob) return
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = suvadiFileName(suvadi)
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
  }

  const share = async () => {
    const blob = await makeFile()
    if (!blob) return
    const file = new File([blob], suvadiFileName(suvadi), { type: 'image/png' })
    if (!navigator.canShare({ files: [file] })) {
      await download()
      return
    }
    try {
      await navigator.share({ files: [file], title: `${T.title} · ${suvadi.topic}` })
    } catch {
      // The reader closed the share sheet; nothing to report.
    }
  }

  return (
    <section className="av-olai" aria-labelledby="av-olai-h" lang="ta">
      <h2 id="av-olai-h" className="av-h2">
        {T.title}
      </h2>
      <p className="av-small" style={{ marginTop: 0 }}>
        {T.lead}
      </p>
      <div className="av-olai-bundle">
        <div className="av-olai-board" aria-hidden="true" />
        <ol className="av-olai-leaves" aria-label={T.leaves(suvadi.leaves.length)}>
          {suvadi.leaves.map((leaf) => (
            <Leaf key={leaf.n} leaf={leaf} />
          ))}
        </ol>
        <div className="av-olai-board" aria-hidden="true" />
      </div>
      <div className="av-row" style={{ marginTop: '0.8rem' }}>
        <button type="button" className="av-btn" onClick={download} disabled={state === 'drawing'}>
          <Download size={18} aria-hidden="true" />
          {state === 'drawing' ? T.drawing : T.download}
        </button>
        {canShare && (
          <button type="button" className="av-btn" data-variant="ghost" onClick={share} disabled={state === 'drawing'}>
            <Share2 size={18} aria-hidden="true" />
            {T.share}
          </button>
        )}
      </div>
      {state === 'failed' && (
        <p className="av-notice" data-tone="error" role="alert" style={{ marginTop: '0.6rem' }}>
          {T.failed}
        </p>
      )}
    </section>
  )
}
