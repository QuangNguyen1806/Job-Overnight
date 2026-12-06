import { useState, type FormEvent } from 'react'
import { useDesk } from '../state/DeskState'
import type { Profile as ProfileData } from '../data/mock'

export default function Profile() {
  const { profile, saveProfile } = useDesk()
  const [draft, setDraft] = useState<ProfileData>(profile)
  const [skillsText, setSkillsText] = useState(profile.skills.join(', '))
  const [saved, setSaved] = useState(false)

  function update<K extends keyof ProfileData>(key: K, value: ProfileData[K]) {
    setSaved(false)
    setDraft({ ...draft, [key]: value })
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    const next = {
      ...draft,
      skills: skillsText
        .split(',')
        .map((skill) => skill.trim())
        .filter(Boolean),
      minimumMatchScore: Math.min(100, Math.max(75, Number(draft.minimumMatchScore) || 75)),
    }
    saveProfile(next)
    setDraft(next)
    setSaved(true)
  }

  return (
    <article className="sheet">
      <h1>Profile</h1>
      <p className="lede">
        Overnight fill only uses what you save here. It will not invent a phone number, a skill, or a
        salary.
      </p>

      <form className="form" onSubmit={onSubmit}>
        <label>
          Name
          <input value={draft.name} onChange={(event) => update('name', event.target.value)} />
        </label>
        <label>
          Email
          <input
            type="email"
            value={draft.email}
            onChange={(event) => update('email', event.target.value)}
          />
        </label>
        <label>
          Resume
          <textarea rows={6} value={draft.resumeText} onChange={(event) => update('resumeText', event.target.value)} />
        </label>
        <label>
          Skills, separated by commas
          <input
            value={skillsText}
            onChange={(event) => {
              setSaved(false)
              setSkillsText(event.target.value)
            }}
          />
        </label>
        <label>
          Work history
          <textarea
            rows={3}
            value={draft.workExperience}
            onChange={(event) => update('workExperience', event.target.value)}
          />
        </label>
        <label>
          Education
          <input value={draft.education} onChange={(event) => update('education', event.target.value)} />
        </label>
        <label>
          Minimum salary
          <input
            type="number"
            min={0}
            value={draft.minimumSalary}
            onChange={(event) => update('minimumSalary', Number(event.target.value))}
          />
        </label>
        <label>
          Work arrangement
          <select
            value={draft.workArrangement}
            onChange={(event) => update('workArrangement', event.target.value as ProfileData['workArrangement'])}
          >
            <option>Remote</option>
            <option>Hybrid</option>
            <option>On-site</option>
          </select>
        </label>
        <label>
          Minimum match score (75 to 100)
          <input
            type="number"
            min={75}
            max={100}
            value={draft.minimumMatchScore}
            onChange={(event) => update('minimumMatchScore', Number(event.target.value))}
          />
        </label>
        <label>
          Workplace notes
          <textarea
            rows={3}
            value={draft.workplaceNotes}
            onChange={(event) => update('workplaceNotes', event.target.value)}
          />
        </label>
        <div className="actions">
          <button className="btn" type="submit">
            Save profile
          </button>
          {saved ? <span className="notice">Profile saved for this session.</span> : null}
        </div>
      </form>
    </article>
  )
}
