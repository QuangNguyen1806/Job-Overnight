import { useState, type FormEvent } from 'react'
import { useDesk } from '../state/DeskState'

export default function CheckIns() {
  const { checkIns, saveFeedback, setFrequency } = useDesk()
  const sent = checkIns.find((item) => item.completion_status === 'sent')
  const [days, setDays] = useState(checkIns[0]?.frequency_in_days ?? 14)
  const [note, setNote] = useState('')
  const [frequencyMessage, setFrequencyMessage] = useState<string | null>(null)
  const [feedbackMessage, setFeedbackMessage] = useState<string | null>(null)

  function onFrequency(event: FormEvent) {
    event.preventDefault()
    const error = setFrequency(days)
    setFrequencyMessage(error ?? 'Schedule saved.')
  }

  return (
    <article className="sheet">
      <h1>Check-ins</h1>
      <p className="lede">
        The email is sent by the check-in worker, not by this page. A note is stored only after that
        email has been sent. Saving a note schedules the next one.
      </p>

      <h2>How often</h2>
      <form className="form" onSubmit={onFrequency}>
        <label>
          Days between notes (1 to 365)
          <input
            type="number"
            min={1}
            max={365}
            value={days}
            onChange={(event) => {
              setFrequencyMessage(null)
              setDays(Number(event.target.value))
            }}
          />
        </label>
        <div className="actions">
          <button className="btn" type="submit">
            Save schedule
          </button>
          {frequencyMessage ? <span className="notice">{frequencyMessage}</span> : null}
        </div>
      </form>

      <h2>Sent, waiting for a note</h2>
      {sent ? (
        <form
          className="form"
          onSubmit={(event) => {
            event.preventDefault()
            const error = saveFeedback(sent.check_in_id, note)
            setFeedbackMessage(error ?? 'Note saved. The next check-in is scheduled.')
            if (!error) setNote('')
          }}
        >
          <p className="quiet">{sent.due_label}. Interviews, offers, or whether this has been useful.</p>
          <label>
            Your note
            <textarea rows={4} value={note} onChange={(event) => setNote(event.target.value)} />
          </label>
          <div className="actions">
            <button className="btn" type="submit">
              Save note
            </button>
          </div>
          {feedbackMessage ? <p className="notice">{feedbackMessage}</p> : null}
        </form>
      ) : (
        <p className="notice">No sent check-in. Feedback cannot be recorded yet.</p>
      )}

      <h2>Record</h2>
      <ul className="queue">
        {checkIns.map((item) => (
          <li key={item.check_in_id}>
            <div className="plain-row">
              <span>
                <span className="row-title">{item.due_label}</span>
                <span className="quiet">{item.completion_status}</span>
                <span className="quiet">{item.user_feedback || 'No note recorded.'}</span>
              </span>
            </div>
          </li>
        ))}
      </ul>
    </article>
  )
}
