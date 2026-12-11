/** One journal entry as a card in a list: kind, topic, poets, counts, date. */
import { Link } from 'react-router-dom'
import { COPY, councilMember, formatDate } from '../../../data/avaiCouncil'
import { entryTurnCount, entryVerseIds } from '../../../data/avaiJournal'
import { Emblem } from './parts'

const T = COPY.records

function speakers(entry) {
  if (entry.kind === 'discuss') return ['nakkirar', ...(entry.discussion?.participants || [])]
  return [...new Set((entry.turns || []).map((t) => t.pulavar || entry.poet).filter(Boolean))]
}

export default function RecordCard({ entry }) {
  const ids = speakers(entry).slice(0, 5)
  return (
    <Link to={`/avai/records/${encodeURIComponent(entry.id)}`} className="av-choice" lang="ta">
      <span style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', minWidth: 0, flex: 1 }}>
        <span className="av-small">
          {entry.kind === 'discuss' ? T.kindDiscuss : T.kindAsk} · {formatDate(entry.updatedAt)}
        </span>
        <span className="av-choice-title">{entry.topic}</span>
        <span className="av-row" style={{ gap: '0.25rem' }}>
          {ids.map((id) => (
            <Emblem key={id} id={id} size="sm" />
          ))}
          <span className="av-sr">{ids.map((id) => councilMember(id).name).join(', ')}</span>
          <span className="av-small" style={{ marginLeft: '0.3rem' }}>
            {T.turns(entryTurnCount(entry))} · {T.verses(entryVerseIds(entry).length)}
          </span>
        </span>
      </span>
    </Link>
  )
}
