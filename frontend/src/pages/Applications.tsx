import { Link } from 'react-router-dom'
import { mockApplications } from '../data/mock'

function statusBadge(status: string) {
  if (status === 'submitted') return 'badge badge-ok'
  if (status === 'ready_for_review') return 'badge badge-warn'
  return 'badge badge-bad'
}

export default function Applications() {
  return (
    <section>
      <h1 className="page-title">Applications</h1>
      <p className="page-sub">Review autofilled drafts before anything is submitted.</p>

      <div className="stack">
        {mockApplications.map((app) => (
          <article key={app.id} className="panel">
            <div className="row">
              <div>
                <h2>
                  <Link className="list-link" to={`/applications/${app.id}`}>
                    {app.jobTitle}
                  </Link>
                </h2>
                <p className="meta">{app.company}</p>
                <div style={{ marginTop: '0.75rem' }}>
                  <span className={statusBadge(app.status)}>
                    {app.status.replaceAll('_', ' ')}
                  </span>{' '}
                  <span className="muted-note">autofill: {app.autofillStatus}</span>
                </div>
              </div>
            </div>
          </article>
        ))}
      </div>
    </section>
  )
}
