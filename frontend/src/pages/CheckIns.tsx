import { useState, type FormEvent } from 'react'
import { useDesk } from '../state/DeskState'

export default function CheckIns() {
  const { checkIns, saveFeedback, setFrequency } = useDesk()
  const open = checkIns.find((item) => item.status === 'pending' || item.status === 'failed')
  const past = checkIns.filter((item) => item.status === 'completed' || item.status === 'sent')
  const [days, setDays] = useState(open?.frequencyInDays ?? 14)
  const [note, setNote] = useState(open?.feedback ?? '')
  const [frequencySaved, setFrequencySaved] = useState(false)

  function onFrequency(event: FormEvent) {
    event.preventDefault()
    const next = Math.max(1, Number(days) || 1)
    setDays(next)
    setFrequency(next)
    setFrequencySaved(true)
  }

  return (
    <article className="sheet">
      <h1>Check-ins</h1>
      <p className="lede">
        A short note on a schedule you pick. Tell us if an interview or an offer happened, and the next
        round of jobs can follow that.
      </p>

      <h2>How often</h2>
      <form className="form" onSubmit={onFrequency}>
        <label>
          Days between notes
          <input
            type="number"
            min={1}
            value={days}
            onChange={(event) => {
              setFrequencySaved(false)
              setDays(Number(event.target.value))
            }}
          />
        </label>
        <div className="actions">
          <button className="btn" type="submit">
            Save schedule
          </button>
          {frequencySaved ? <span className="notice">Schedule saved for this session.</span> : null}
        </div>
      </form>

      <h2>Waiting on you</h2>
      {open ? (
        <form
          className="form"
          onSubmit={(event) => {
            event.preventDefault()
            if (note.trim() === '') return
            saveFeedback(open.id, note.trim())
          }}
        >
          <p className="quiet">
            {open.dueLabel}. {open.about}
          </p>
          <label>
            Your note
            <textarea rows={4} value={note} onChange={(event) => setNote(event.target.value)} />
          </label>
          <div className="actions">
            <button className="btn" type="submit" disabled={note.trim() === ''}>
              Save note
            </button>
          </div>
        </form>
      ) : (
        <p className="notice">No check-in is waiting. The next one follows the schedule above.</p>
      )}

      {past.length > 0 ? (
        <>
          <h2>Earlier notes</h2>
          <ul className="queue">
            {past.map((item) => (
              <li key={item.id}>
                <div className="plain-row">
                  <span>
                    <span className="row-title">{item.dueLabel}</span>
                    <span className="quiet">{item.feedback || 'No note recorded.'}</span>
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </article>
  )
}
