import { useState } from 'react'
import { SCRIPT_LETTERS, SCRIPT_TIMELINE, INSCRIPTIONS, OLD_WORDS, CONTACT_LANGUAGES } from '../../data/sangamLanguage'
import useAppStore from '../../store/useAppStore'
import './sangamLanguage.css'

const t = (language, v) => (v && typeof v === 'object' ? v[language] || v.en : v)

/**
 * "Language of Sangam" showcase.
 * Inscription aesthetic for script (stone slab, carved glyphs);
 * bubble aesthetic for concepts (words, language contacts).
 * `compact` renders a shorter version for the World overview tab.
 */
export default function SangamLanguage({ compact = false }) {
  const language = useAppStore((s) => s.language)
  const L = (ta, en) => (language === 'ta' ? ta : en)
  const ta = language === 'ta' ? 'tamil' : ''
  const [letter, setLetter] = useState(SCRIPT_LETTERS[19]) // ழ
  const [contact, setContact] = useState(CONTACT_LANGUAGES[2].id)
  const activeContact = CONTACT_LANGUAGES.find((c) => c.id === contact)
  const words = compact ? OLD_WORDS.slice(0, 8) : OLD_WORDS

  return (
    <section className="sl-root space-y-6" aria-labelledby="sl-title">
      <header className="text-center">
        <p className="sl-eyebrow">{L('சங்கத் தமிழ் · தமிழி', 'Sangam Tamil · Tamiḻi')}</p>
        <h2 id="sl-title" className={`mt-1 text-2xl font-extrabold text-primary sm:text-3xl ${ta}`}>
          {L('சங்கத்தின் மொழி', 'The language of Sangam')}
        </h2>
        <p className={`mx-auto mt-2 max-w-2xl text-sm leading-relaxed text-muted ${ta}`}>
          {L(
            'இரண்டாயிரம் ஆண்டுகளுக்கு முன் கல்லில் பொறிக்கப்பட்ட எழுத்து, இன்றும் பேசப்படும் சொற்கள், கடல் கடந்த மொழித் தொடர்புகள்.',
            'A script cut into stone two thousand years ago, words still spoken today, and contacts that crossed the sea.'
          )}
        </p>
      </header>

      {/* ── Script: stone slab ─────────────────────────── */}
      <div className="grid gap-4 lg:grid-cols-[1.15fr_1fr]">
        <div className="sl-stone">
          <div className="flex items-baseline justify-between gap-2">
            <h3 className={`sl-stone-title ${ta}`}>{L('தமிழி எழுத்து', 'Tamil-Brahmi letters')}</h3>
            <span className="sl-stone-sub">{L('தொட்டுப் பாருங்கள்', 'tap a glyph')}</span>
          </div>
          <div className="sl-glyph-grid" role="listbox" aria-label="Tamil-Brahmi letters">
            {SCRIPT_LETTERS.map((g) => (
              <button
                key={g.roman}
                type="button"
                role="option"
                aria-selected={letter.roman === g.roman}
                onMouseEnter={() => setLetter(g)}
                onFocus={() => setLetter(g)}
                onClick={() => setLetter(g)}
                className={`sl-glyph ${letter.roman === g.roman ? 'is-active' : ''} ${g.tamilOnly ? 'is-tamil' : ''}`}
                title={`${g.tamil} · ${g.roman}`}
              >
                <span className="brahmi">{g.brahmi}</span>
              </button>
            ))}
          </div>
          <div className="sl-reading">
            <span className="brahmi sl-reading-big">{letter.brahmi}</span>
            <span className="sl-arrow">→</span>
            <span className="tamil sl-reading-big sl-modern">{letter.tamil}</span>
            <span className="sl-roman">{letter.roman}</span>
            {letter.tamilOnly && (
              <span className={`sl-badge ${ta}`}>{L('தமிழுக்கே உரியது', 'unique to Tamil')}</span>
            )}
          </div>
          <p className={`sl-foot ${ta}`}>
            {L(
              'ழ, ற, ன — இந்த மூன்றுக்கும் அசோகப் பிராமியில் எழுத்து இல்லை; தமிழர் புதிதாக உருவாக்கினர்.',
              'ḻa, ṟa and ṉa had no Asokan Brahmi letter — Tamil scribes invented them.'
            )}
          </p>
        </div>

        {/* timeline */}
        <ol className="sl-timeline">
          {SCRIPT_TIMELINE.map((s, i) => (
            <li key={s.id} className="sl-step" style={{ '--i': i }}>
              <span className="sl-dot" />
              <div>
                <p className={`text-sm font-bold text-primary ${ta}`}>
                  {L(s.ta, s.en)} <span className="ml-1 font-mono text-[10px] font-normal text-faint">{s.era}</span>
                </p>
                <p className={`text-xs leading-relaxed text-muted ${ta}`}>{t(language, s.note)}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>

      {/* ── Inscriptions ───────────────────────────────── */}
      {!compact && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {INSCRIPTIONS.map((ins) => (
            <article key={ins.id} className="sl-plaque">
              <p className={`sl-plaque-name ${ta}`}>{L(ins.ta, ins.en)}</p>
              <p className="sl-plaque-meta">
                <span className={ta}>{t(language, ins.place)}</span> · {t(language, ins.era)}
              </p>
              <p className={`mt-2 text-xs leading-relaxed text-muted ${ta}`}>{t(language, ins.note)}</p>
            </article>
          ))}
        </div>
      )}

      {/* ── Words: bubbles ─────────────────────────────── */}
      <div className="rounded-3xl border border-line bg-surface/70 p-4 backdrop-blur">
        <h3 className={`mb-3 text-sm font-bold text-primary ${ta}`}>
          {L('சங்கச் சொற்கள்', 'Words from the poems')}
          <span className="ml-2 text-xs font-normal text-faint">{L('அன்றைய பொருளுடன்', 'with their Sangam meaning')}</span>
        </h3>
        <div className="sl-bubbles">
          {words.map((w, i) => (
            <div key={w.word} className="sl-bubble" style={{ '--s': w.weight, '--i': i }} tabIndex={0}>
              <span className="tamil sl-bubble-word">{w.word}</span>
              <span className="sl-bubble-roman">{w.roman}</span>
              <span className="sl-bubble-tip">
                <strong>{w.en}</strong>
                <em className="tamil">{w.src}</em>
              </span>
            </div>
          ))}
        </div>
        <p className="mt-3 text-center text-xs text-muted">
          <span className="tamil font-semibold text-primary">“யாதும் ஊரே யாவரும் கேளிர்”</span> — {L('கணியன் பூங்குன்றன், புறம் 192', 'Kaṇiyaṉ Pūṅkuṉṟaṉ, Puṟam 192: “every town is my town, everyone my kin”')}
        </p>
      </div>

      {/* ── Contact languages: orbit bubbles ───────────── */}
      <div className="grid items-center gap-4 md:grid-cols-[minmax(0,320px)_1fr]">
        <div className="sl-orbit" aria-label="Languages in contact">
          <div className="sl-orbit-core tamil">தமிழ்</div>
          {CONTACT_LANGUAGES.map((c, i) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setContact(c.id)}
              onMouseEnter={() => setContact(c.id)}
              className={`sl-orbit-node ${contact === c.id ? 'is-active' : ''}`}
              style={{ '--a': `${(i / CONTACT_LANGUAGES.length) * 360 - 90}deg`, '--c': c.color }}
            >
              <span className={ta}>{L(c.ta, c.en).split(' ')[0]}</span>
            </button>
          ))}
        </div>
        {activeContact && (
          <div className="sl-contact-card" style={{ '--c': activeContact.color }}>
            <p className={`text-lg font-bold ${ta}`} style={{ color: activeContact.color }}>{L(activeContact.ta, activeContact.en)}</p>
            <p className={`mt-1 text-sm leading-relaxed text-muted ${ta}`}>{t(language, activeContact.note)}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {activeContact.examples.map((ex) => (
                <span key={ex.a} className="sl-pair">
                  <span className="italic">{ex.a}</span>
                  <span className="opacity-50">↔</span>
                  <span className="tamil font-semibold">{ex.b}</span>
                  <span className="text-faint">· {ex.gloss}</span>
                  {ex.proposed && <span className="sl-proposed">{L('கருதுகோள்', 'proposed')}</span>}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
