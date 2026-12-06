
import {
  useEffect,
  useState,
  type FormEvent,
} from 'react'

import { useParams } from 'react-router-dom'
import { useAuth } from '../state/AuthState'

import {
  getCheckIns,
  updateCheckInFrequency,
  submitCheckInFeedback,
} from '../api/checkins'

import type { CheckIn } from '../types/checkin'


function formatDate(date: string) {
  return new Date(date).toLocaleString()
}


export default function CheckIns() {
  const { user } = useAuth()
  const { checkInId } = useParams()

  const userId = user?.user_id

  const [checkIns, setCheckIns] =
    useState<CheckIn[]>([])

  const [days, setDays] = useState(7)
  const [note, setNote] = useState('')

  const [loading, setLoading] = useState(true)

  const [savingFrequency, setSavingFrequency] =
    useState(false)

  const [savingFeedback, setSavingFeedback] =
    useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [frequencyMessage, setFrequencyMessage] =
    useState<string | null>(null)

  const [feedbackMessage, setFeedbackMessage] =
    useState<string | null>(null)

  const [refresh, setRefresh] = useState(0)


  const selectedCheckIn = checkInId
    ? checkIns.find(
        (item) => item.check_in_id === checkInId,
      )
    : undefined

  const sent = checkInId
    ? selectedCheckIn?.completion_status === 'sent'
      ? selectedCheckIn
      : undefined
    : checkIns.find(
        (item) => item.completion_status === 'sent',
      )

  const outstandingSent = checkIns.some(
    (item) => item.completion_status === 'sent',
  )

  const nextCheckIn = checkIns
    .filter(
      (item) =>
        item.completion_status === 'pending' ||
        item.completion_status === 'failed',
    )
    .sort(
      (a, b) =>
        new Date(a.due_date).getTime() -
        new Date(b.due_date).getTime(),
    )[0]

  const canUpdateFrequency =
    Boolean(nextCheckIn) && !outstandingSent


  useEffect(() => {
    let active = true

    async function loadCheckIns() {
      setLoading(true)
      setError(null)

      if (!userId) {
        setLoading(false)
        return
      }

      try {
        const result = await getCheckIns(userId)

        if (!active) return

        setCheckIns(result)

        const upcoming = result
          .filter(
            (item) =>
              item.completion_status === 'pending' ||
              item.completion_status === 'failed',
          )
          .sort(
            (a, b) =>
              new Date(a.due_date).getTime() -
              new Date(b.due_date).getTime(),
          )[0]

        setDays(
          upcoming?.frequency_in_days ??
          result[0]?.frequency_in_days ??
          7,
        )

      } catch (err) {
        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to retrieve check-ins.',
        )
      } finally {
        if (active) setLoading(false)
      }
    }

    void loadCheckIns()

    return () => {
      active = false
    }
  }, [userId, refresh])


  useEffect(() => {
    setNote('')
    setFeedbackMessage(null)
  }, [userId, checkInId])


  async function onFrequency(event: FormEvent) {
    event.preventDefault()

    if (!userId || savingFrequency) return

    setFrequencyMessage(null)

    if (!canUpdateFrequency) {
      setFrequencyMessage(
        'An upcoming check-in is required before changing the frequency.',
      )
      return
    }

    if (
      !Number.isInteger(days) ||
      days < 1 ||
      days > 365
    ) {
      setFrequencyMessage(
        'Frequency must be between 1 and 365 days.',
      )
      return
    }

    setSavingFrequency(true)

    try {
      await updateCheckInFrequency(userId, days)

      setFrequencyMessage('Schedule saved.')

      setRefresh((value) => value + 1)

    } catch (err) {
      setFrequencyMessage(
        err instanceof Error
          ? err.message
          : 'Unable to update schedule.',
      )
    } finally {
      setSavingFrequency(false)
    }
  }


  async function onFeedback(event: FormEvent) {
    event.preventDefault()

    if (!sent || savingFeedback) return

    setFeedbackMessage(null)

    const feedback = note.trim()

    if (!feedback) {
      setFeedbackMessage('Please enter a note.')
      return
    }

    if (feedback.length > 5000) {
      setFeedbackMessage(
        'Feedback cannot exceed 5000 characters.',
      )
      return
    }

    setSavingFeedback(true)

    try {
      await submitCheckInFeedback(
        sent.check_in_id,
        feedback,
      )

      setNote('')

      setFeedbackMessage(
        'Note saved. The next check-in is scheduled.',
      )

      setRefresh((value) => value + 1)

    } catch (err) {
      setFeedbackMessage(
        err instanceof Error
          ? err.message
          : 'Unable to save feedback.',
      )
    } finally {
      setSavingFeedback(false)
    }
  }


  return (
    <article className="sheet">
      <h1>Check-ins</h1>

      <p className="lede">
        The email is sent by the check-in worker,
        not by this page. A note is stored only
        after that email has been sent.
        Saving a note schedules the next one.
      </p>

      <div className="actions">
        <button
          className="btn"
          type="button"
          disabled={
            loading ||
            savingFrequency ||
            savingFeedback
          }
          onClick={() =>
            setRefresh((value) => value + 1)
          }
        >
          Refresh
        </button>
      </div>

      {loading && <p>Loading check-ins...</p>}

      {error && (
        <p className="notice notice-hold">
          {error}
        </p>
      )}

      {!loading && !error && (
        <>

          <h2>Next check-in</h2>

          {nextCheckIn ? (
            <div className="facts">

              <div className="fact">
                <span>Scheduled date</span>
                <strong>
                  {formatDate(nextCheckIn.due_date)}
                </strong>
              </div>

              <div className="fact">
                <span>Frequency</span>
                <strong>
                  Every {nextCheckIn.frequency_in_days} days
                </strong>
              </div>

              <div className="fact">
                <span>Status</span>
                <strong>
                  {nextCheckIn.completion_status}
                </strong>
              </div>

              {nextCheckIn.completion_status ===
                'failed' && (
                <p className="notice notice-hold">
                  Email delivery failed.
                  The worker will retry.
                </p>
              )}

            </div>
          ) : (
            <p className="notice">
              {outstandingSent
                ? 'Waiting for feedback before scheduling the next check-in.'
                : 'No upcoming check-in is scheduled. A check-in is created after an application is submitted.'}
            </p>
          )}

          <h2>How often</h2>

          <form
            className="form"
            onSubmit={onFrequency}
          >
            <label>
              Days between notes (1 to 365)

              <input
                type="number"
                min={1}
                max={365}
                step={1}
                required
                value={days}
                disabled={
                  savingFrequency ||
                  !canUpdateFrequency
                }
                onChange={(event) => {
                  setFrequencyMessage(null)
                  setDays(Number(event.target.value))
                }}
              />
            </label>

            {outstandingSent && (
              <p className="quiet">
                Complete your outstanding feedback
                before changing the schedule.
              </p>
            )}

            <div className="actions">
              <button
                className="btn"
                type="submit"
                disabled={
                  savingFrequency ||
                  !canUpdateFrequency
                }
              >
                {savingFrequency
                  ? 'Saving...'
                  : 'Save schedule'}
              </button>

              {frequencyMessage && (
                <span className="notice">
                  {frequencyMessage}
                </span>
              )}
            </div>
          </form>

          <h2>Sent, waiting for a note</h2>

          {feedbackMessage && (
            <p className="notice">
              {feedbackMessage}
            </p>
          )}

          {sent ? (
            <form
              className="form"
              onSubmit={onFeedback}
            >
              <p className="quiet">
                {formatDate(sent.due_date)}.
                Interviews, offers, or whether
                this has been useful.
              </p>

              <label>
                Your note

                <textarea
                  rows={4}
                  value={note}
                  maxLength={5000}
                  required
                  disabled={savingFeedback}
                  onChange={(event) =>
                    setNote(event.target.value)
                  }
                />
              </label>

              <span className="quiet">
                {note.length}/5000 characters
              </span>

              <div className="actions">
                <button
                  className="btn"
                  type="submit"
                  disabled={
                    savingFeedback ||
                    !note.trim()
                  }
                >
                  {savingFeedback
                    ? 'Saving...'
                    : 'Save note'}
                </button>
              </div>
            </form>
          ) : (
            <p className="notice">
              {checkInId
                ? !selectedCheckIn
                  ? 'Check-in not found.'
                  : selectedCheckIn.completion_status ===
                      'completed'
                    ? 'Feedback has already been recorded.'
                    : 'This check-in is not awaiting feedback.'
                : 'No sent check-in. Feedback cannot be recorded yet.'}
            </p>
          )}

          <h2>Record</h2>

          {checkIns.length === 0 && (
            <p className="quiet">
              No check-in records yet.
            </p>
          )}

          <ul className="queue">
            {checkIns.map((item) => (
              <li key={item.check_in_id}>
                <div className="plain-row">
                  <span>

                    <span className="row-title">
                      {formatDate(item.due_date)}
                    </span>

                    <span className="quiet">
                      Status: {item.completion_status}
                    </span>

                    <span className="quiet">
                      Frequency: every{' '}
                      {item.frequency_in_days} days
                    </span>

                    <span className="quiet">
                      {item.user_feedback ||
                        'No note recorded.'}
                    </span>

                  </span>
                </div>
              </li>
            ))}
          </ul>

        </>
      )}
    </article>
  )
}
