import { useState, type FormEvent } from 'react'
import { mockProfile } from '../data/mock'

export default function Profile() {
  const [profile, setProfile] = useState(mockProfile)
  const [skillsText, setSkillsText] = useState(mockProfile.skills.join(', '))
  const [saved, setSaved] = useState(false)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setProfile({
      ...profile,
      skills: skillsText
        .split(',')
        .map((skill) => skill.trim())
        .filter(Boolean),
    })
    setSaved(true)
  }

  return (
    <section>
      <h1 className="page-title">Profile</h1>
      <p className="page-sub">Mock profile data only — not saved to a backend yet.</p>

      <form className="panel form-grid" onSubmit={handleSubmit}>
        <label>
          Name
          <input
            value={profile.name}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, name: e.target.value })
            }}
          />
        </label>
        <label>
          Email
          <input
            type="email"
            value={profile.email}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, email: e.target.value })
            }}
          />
        </label>
        <label>
          Skills (comma-separated)
          <input
            value={skillsText}
            onChange={(e) => {
              setSaved(false)
              setSkillsText(e.target.value)
            }}
          />
        </label>
        <label>
          Resume snippet
          <textarea
            rows={4}
            value={profile.resumeSnippet}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, resumeSnippet: e.target.value })
            }}
          />
        </label>
        <label>
          Minimum salary
          <input
            type="number"
            value={profile.minimumSalary}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, minimumSalary: Number(e.target.value) })
            }}
          />
        </label>
        <label>
          Work preference
          <select
            value={profile.workPreference}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, workPreference: e.target.value })
            }}
          >
            <option>Remote</option>
            <option>Hybrid</option>
            <option>On-site</option>
          </select>
        </label>
        <label>
          Minimum match score (MMT)
          <input
            type="number"
            min={75}
            max={100}
            value={profile.minimumMatchScore}
            onChange={(e) => {
              setSaved(false)
              setProfile({ ...profile, minimumMatchScore: Number(e.target.value) })
            }}
          />
        </label>

        <div className="cta-row">
          <button className="btn btn-primary" type="submit">
            Save locally
          </button>
          {saved ? <span className="muted-note">Saved in this browser session.</span> : null}
        </div>
      </form>
    </section>
  )
}
