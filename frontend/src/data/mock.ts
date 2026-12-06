export type ResumeProfile = {
  name: string
  email: string
  phone: string
  location: string
  professional_summary: string
  technical_skills: string[]
  soft_skills: string[]
  experience: { company: string; position: string; responsibilities: string }[]
  education: { institution: string; degree_title: string; field_of_study: string }[]
}

export type Weakness = {
  section: string
  issue: string
  severity: 'low' | 'medium' | 'high'
  recommendation: string
}

export type ResumeAnalysis = {
  overall_score: number
  summary: string
  category_scores: {
    completeness: number
    clarity: number
    experience_quality: number
    skills_presentation: number
    achievements: number
  }
  strengths: string[]
  weaknesses: Weakness[]
  missing_information: string[]
  improvements: string[]
}

export type RequirementMatch = {
  requirement: string
  category: 'technical_skill' | 'experience' | 'other'
  importance: 'required' | 'preferred'
  status: 'matched' | 'partially_matched' | 'not_demonstrated'
  evidence: string | null
  explanation: string
}

export type SkillGap = {
  skill: string
  priority: 'high' | 'medium' | 'low'
  gap_type: 'not_demonstrated' | 'insufficient_evidence'
  explanation: string
  recommendation: string
}

export type JobComparison = {
  overall_score: number
  required_score: number
  preferred_score: number | null
  summary: string
  strengths: string[]
  matched_requirements: RequirementMatch[]
  partially_matched_requirements: RequirementMatch[]
  missing_requirements: RequirementMatch[]
  unassessed_requirements: RequirementMatch[]
  skill_gaps: SkillGap[]
  improvements: string[]
}

export type AppStatus = 'draft' | 'pending_review' | 'approved' | 'discarded'
export type AutofillStatus =
  | 'not_started'
  | 'form_detected'
  | 'data_retrieved'
  | 'mapping_fields'
  | 'populating_form'
  | 'review_required'
  | 'ready_for_review'
  | 'completed'
  | 'error'
export type SubmissionStatus = 'not_submitted' | 'submitted' | 'failed'

export type ApplicationField = {
  field_name: string
  required_field: boolean
  value: string
  validation_status: 'pending' | 'valid' | 'invalid' | 'manual_entry_required'
  review_reason: string | null
}

export type Application = {
  application_id: string
  listing_id: string
  job_title: string
  company_name: string | null
  location: string | null
  application_url: string | null
  status: AppStatus
  autofill_status: AutofillStatus
  submission_status: SubmissionStatus
  created_at: string
  updated_at: string
  submitted_at: string | null
  last_error: string | null
  resume_uploaded: boolean | null
  total_fields: number
  populated_fields: number
  verified_fields: number
  manual_review_count: number
  message: string | null
  fields: ApplicationField[]
}

export type CheckInStatus = 'pending' | 'sent' | 'completed' | 'failed'

export type CheckIn = {
  check_in_id: string
  due_label: string
  completion_status: CheckInStatus
  frequency_in_days: number
  user_feedback: string | null
  application_id: string | null
}

export const initialResume: ResumeProfile = {
  name: 'Alex Rivera',
  email: 'alex.rivera@example.com',
  phone: '347-555-0148',
  location: 'New York, NY',
  professional_summary:
    'I build internal tools for operations teams. Three years with React and Python, mostly forms, queues, and the screens people use all day.',
  technical_skills: ['TypeScript', 'React', 'Python', 'SQL'],
  soft_skills: ['Writing for operators'],
  experience: [
    {
      company: 'Lumen Desk',
      position: 'Product engineer',
      responsibilities: 'Shipped the night-dispatch queue and the late-trip report.',
    },
  ],
  education: [
    {
      institution: 'City College of New York',
      degree_title: "Bachelor's Degree",
      field_of_study: 'Computer Science',
    },
  ],
}

const WEIGHTS = {
  completeness: 0.15,
  clarity: 0.2,
  experience_quality: 0.25,
  skills_presentation: 0.2,
  achievements: 0.2,
}

export function analyzeStoredResume(resume: ResumeProfile): ResumeAnalysis {
  const missing: string[] = []
  if (!resume.phone.trim()) missing.push('Phone number')
  if (!resume.professional_summary.trim()) missing.push('Professional summary')
  if (resume.experience.length === 0) missing.push('Work experience')
  if (resume.technical_skills.length === 0) missing.push('Technical skills')

  const completeness = Math.max(0, 100 - missing.length * 20)
  const clarity = resume.professional_summary.trim().length >= 80 ? 78 : 46
  const experience_quality = resume.experience.some((item) => item.responsibilities.trim().length > 20) ? 74 : 40
  const skills_presentation = Math.min(100, 40 + resume.technical_skills.length * 12)
  const achievements = resume.experience.some((item) => /\d/.test(item.responsibilities)) ? 70 : 35
  const category_scores = { completeness, clarity, experience_quality, skills_presentation, achievements }
  const overall_score = Math.round(
    category_scores.completeness * WEIGHTS.completeness +
      category_scores.clarity * WEIGHTS.clarity +
      category_scores.experience_quality * WEIGHTS.experience_quality +
      category_scores.skills_presentation * WEIGHTS.skills_presentation +
      category_scores.achievements * WEIGHTS.achievements,
  )

  const weaknesses: Weakness[] = []
  if (achievements < 60) {
    weaknesses.push({
      section: 'experience',
      issue: 'Responsibilities do not include a measurable result.',
      severity: 'medium',
      recommendation: 'Add a number that is already true. Do not invent one.',
    })
  }
  if (missing.includes('Phone number')) {
    weaknesses.push({
      section: 'contact',
      issue: 'Phone is empty.',
      severity: 'high',
      recommendation: 'Add the phone number from the original resume.',
    })
  }

  return {
    overall_score,
    summary: missing.length
      ? `The stored resume is missing ${missing.join(', ')}.`
      : 'The stored resume has contact details, a summary, experience, and technical skills.',
    category_scores,
    strengths: resume.technical_skills.slice(0, 3).map((skill) => `${skill} is listed on the resume.`),
    weaknesses,
    missing_information: missing,
    improvements: weaknesses.map((item) => item.recommendation),
  }
}

const KNOWN_SKILLS = ['TypeScript', 'React', 'Python', 'SQL', 'Go', 'Kubernetes', 'Terraform', 'Docker', 'Java', 'AWS']

export function compareToPosting(resume: ResumeProfile, jobListing: string): JobComparison {
  const text = jobListing.toLowerCase()
  const owned = new Set(resume.technical_skills.map((skill) => skill.toLowerCase()))
  const mentioned = KNOWN_SKILLS.filter((skill) => text.includes(skill.toLowerCase()))
  const matched_requirements: RequirementMatch[] = []
  const missing_requirements: RequirementMatch[] = []
  const skill_gaps: SkillGap[] = []

  for (const skill of mentioned) {
    if (owned.has(skill.toLowerCase())) {
      matched_requirements.push({
        requirement: skill,
        category: 'technical_skill',
        importance: 'required',
        status: 'matched',
        evidence: `${skill} is on the stored resume.`,
        explanation: 'The posting names this skill and the resume lists it.',
      })
    } else {
      missing_requirements.push({
        requirement: skill,
        category: 'technical_skill',
        importance: 'required',
        status: 'not_demonstrated',
        evidence: null,
        explanation: 'The posting names this skill and the stored resume does not.',
      })
      skill_gaps.push({
        skill,
        priority: 'high',
        gap_type: 'not_demonstrated',
        explanation: `${skill} is written in the posting and absent from the resume.`,
        recommendation: `Add ${skill} only if the original resume already shows it.`,
      })
    }
  }

  const requiredTotal = matched_requirements.length + missing_requirements.length
  const required_score = requiredTotal === 0 ? 0 : Math.round((100 * matched_requirements.length) / requiredTotal)

  return {
    overall_score: required_score,
    required_score,
    preferred_score: null,
    summary: requiredTotal
      ? `${matched_requirements.length} of ${requiredTotal} named skills are on the stored resume.`
      : 'No recognized skill names were found in the posting.',
    strengths: matched_requirements.map((item) => item.requirement),
    matched_requirements,
    partially_matched_requirements: [],
    missing_requirements,
    unassessed_requirements: [],
    skill_gaps,
    improvements: skill_gaps.map((gap) => gap.recommendation),
  }
}

export function checkPdf(file: File): Promise<string | null> {
  if (!file.name.toLowerCase().endsWith('.pdf')) return Promise.resolve('Only PDF files are supported.')
  if (file.size > 5 * 1024 * 1024) return Promise.resolve('File exceeds the 5 MB limit.')
  return file.slice(0, 5).arrayBuffer().then((buffer) => {
    const header = new TextDecoder().decode(buffer)
    return header.startsWith('%PDF-') ? null : 'Invalid PDF file.'
  })
}

export const initialApplications: Application[] = [
  {
    application_id: 'app-harborline',
    listing_id: 'listing-harborline',
    job_title: 'Product engineer, rider tools',
    company_name: 'Harborline Transit',
    location: 'Portland, OR',
    application_url: 'https://boards.greenhouse.io/harborline/jobs/441',
    status: 'pending_review',
    autofill_status: 'review_required',
    submission_status: 'not_submitted',
    created_at: 'Dec 5, 9:10 pm',
    updated_at: 'Dec 5, 9:14 pm',
    submitted_at: null,
    last_error: null,
    resume_uploaded: true,
    total_fields: 5,
    populated_fields: 3,
    verified_fields: 3,
    manual_review_count: 2,
    message: 'Autofill results saved. Review and submit the application manually.',
    fields: [
      { field_name: 'Full name', required_field: true, value: 'Alex Rivera', validation_status: 'valid', review_reason: null },
      { field_name: 'Email', required_field: true, value: 'alex.rivera@example.com', validation_status: 'valid', review_reason: null },
      { field_name: 'Phone', required_field: true, value: '347-555-0148', validation_status: 'valid', review_reason: null },
      {
        field_name: 'Work authorization',
        required_field: true,
        value: '',
        validation_status: 'manual_entry_required',
        review_reason: 'This question is not on the stored resume.',
      },
      {
        field_name: 'Portfolio URL',
        required_field: false,
        value: '',
        validation_status: 'pending',
        review_reason: 'Optional. Left blank because the resume has no portfolio URL.',
      },
    ],
  },
  {
    application_id: 'app-paper',
    listing_id: 'listing-paper',
    job_title: 'Full-stack engineer',
    company_name: 'Paper Route Health',
    location: 'Remote',
    application_url: 'https://boards.greenhouse.io/paperroute/jobs/88',
    status: 'draft',
    autofill_status: 'not_started',
    submission_status: 'not_submitted',
    created_at: 'Dec 4, 4:00 pm',
    updated_at: 'Dec 4, 4:00 pm',
    submitted_at: null,
    last_error: null,
    resume_uploaded: null,
    total_fields: 0,
    populated_fields: 0,
    verified_fields: 0,
    manual_review_count: 0,
    message: 'Application prepared. Open the application website to begin autofill.',
    fields: [],
  },
]

export const initialCheckIns: CheckIn[] = [
  {
    check_in_id: 'check-sent',
    due_label: 'Sent this morning',
    completion_status: 'sent',
    frequency_in_days: 14,
    user_feedback: null,
    application_id: null,
  },
  {
    check_in_id: 'check-done',
    due_label: 'Nov 21',
    completion_status: 'completed',
    frequency_in_days: 14,
    user_feedback: 'One phone screen at Harborline. No offer yet.',
    application_id: null,
  },
]

export function confirmBlockReason(application: Application): string | null {
  if (application.submission_status === 'submitted') return 'Submission was already confirmed.'
  if (
    (application.status !== 'pending_review' && application.status !== 'approved') ||
    application.submission_status !== 'not_submitted'
  ) {
    return 'Application is not awaiting submission.'
  }
  if (!['review_required', 'ready_for_review', 'completed'].includes(application.autofill_status)) {
    return 'Autofill review has not been completed.'
  }
  return null
}
