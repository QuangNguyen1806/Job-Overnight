import { Link } from 'react-router-dom'

export default function Home() {
  return (
    <section className="hero">
      <h1>Job Overnight</h1>
      <p>
        Match smarter, autofill with care. Score jobs against your profile, then review every
        application before it goes out.
      </p>
      <div className="cta-row">
        <Link className="btn btn-primary" to="/jobs">
          Browse jobs
        </Link>
        <Link className="btn btn-secondary" to="/profile">
          Set up profile
        </Link>
      </div>
    </section>
  )
}
