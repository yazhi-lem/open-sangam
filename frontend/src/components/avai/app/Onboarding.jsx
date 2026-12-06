/**
 * Onboarding — the three-step welcome to the அவை, shown on the first visit
 * and again from "வழிகாட்டியை மீண்டும் காண்". The last step hands the reader
 * one of three ways in, so the guide ends inside the app, not on a blank page.
 */
import { useEffect, useRef, useState } from 'react'
import { BookMarked, MessageCircle, Users } from 'lucide-react'
import { COPY, COUNCIL, COUNCIL_IDS } from '../../../data/avaiCouncil'
import { AvaiMark, Emblem } from './parts'

const T = COPY.onboarding
const PATHS = [
  { id: 'ask', Icon: MessageCircle, to: '/avai/ask' },
  { id: 'discuss', Icon: Users, to: '/avai/discuss' },
  { id: 'records', Icon: BookMarked, to: '/avai/records' },
]

export default function Onboarding({ onDone }) {
  const [step, setStep] = useState(0)
  const headingRef = useRef(null)
  const total = T.steps.length
  const current = T.steps[step]

  useEffect(() => {
    headingRef.current?.focus()
  }, [step])

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') onDone('/avai')
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onDone])

  return (
    <div className="av-overlay">
      <div className="av-sheet" role="dialog" aria-modal="true" aria-labelledby="av-onboard-title" lang="ta">
        <AvaiMark className="av-sheet-mark" width={60} />
        <p className="av-small" style={{ textAlign: 'center', margin: 0 }}>
          {T.stepOf(step + 1, total)}
        </p>
        <h2
          id="av-onboard-title"
          ref={headingRef}
          tabIndex={-1}
          className="av-h1"
          style={{ textAlign: 'center', marginTop: '0.3rem' }}
        >
          {current.title}
        </h2>
        <p className="av-lead" style={{ textAlign: 'center' }}>
          {current.body}
        </p>

        {step === 1 && (
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {COUNCIL_IDS.map((id) => (
              <li key={id} className="av-choice" style={{ cursor: 'default' }}>
                <Emblem id={id} />
                <span>
                  <span className="av-choice-title">{COUNCIL[id].name}</span>
                  <span className="av-choice-body">{COUNCIL[id].role}</span>
                </span>
              </li>
            ))}
          </ul>
        )}

        {step === 2 &&
          PATHS.map(({ id, Icon, to }) => (
            <button key={id} type="button" className="av-choice" onClick={() => onDone(to)}>
              <span className="av-choice-icon">
                <Icon size={18} aria-hidden="true" />
              </span>
              <span>
                <span className="av-choice-title">{T.paths[id].title}</span>
                <span className="av-choice-body">{T.paths[id].body}</span>
              </span>
            </button>
          ))}

        <div className="av-dots" aria-hidden="true">
          {T.steps.map((s, i) => (
            <span key={s.title} data-on={i === step ? 'true' : 'false'} />
          ))}
        </div>

        <div className="av-row" style={{ justifyContent: 'space-between' }}>
          {step > 0 ? (
            <button type="button" className="av-btn" data-variant="ghost" onClick={() => setStep(step - 1)}>
              {T.back}
            </button>
          ) : (
            <button type="button" className="av-btn" data-variant="ghost" onClick={() => onDone('/avai')}>
              {T.skip}
            </button>
          )}
          {step < total - 1 && (
            <button type="button" className="av-btn" onClick={() => setStep(step + 1)}>
              {T.next}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
