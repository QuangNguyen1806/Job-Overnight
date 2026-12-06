export type Profile = {
  name: string
  email: string
  resumeText: string
  skills: string[]
  education: string
  workExperience: string
  minimumSalary: number
  workArrangement: 'Remote' | 'Hybrid' | 'On-site'
  minimumMatchScore: number
  workplaceNotes: string
}

export type LearningResource = {
  skill: string
  title: string
  url: string
}

export type Job = {
  id: string
  title: string
  company: string
  industry: string
  location: string
  state: string
  salary: number | null
  requiredSkills: string[]
  description: string
  matchScore: number
  resumeScore: number
  companyScore: number | null
  companySummary: string
  strengths: string[]
  concerns: string[]
  failedCriteria: string[]
  autoApplyEligible: boolean
  matchedSkills: string[]
  missingSkills: string[]
  learning: LearningResource[]
  tailoredResume: string
}

export type FieldStatus = 'valid' | 'manual_entry_required' | 'pending'

export type ApplicationField = {
  key: string
  label: string
  value: string
  required: boolean
  status: FieldStatus
  reason?: string
}

export type Application = {
  id: string
  jobId: string
  status: 'draft' | 'pending_review' | 'approved' | 'discarded'
  autofillStatus: 'ready_for_review' | 'completed' | 'error'
  submissionStatus: 'not_submitted' | 'submitted' | 'failed'
  fields: ApplicationField[]
  lastError?: string
}

export type CheckIn = {
  id: string
  dueLabel: string
  status: 'pending' | 'sent' | 'completed' | 'failed'
  frequencyInDays: number
  feedback: string
  about: string
}

export const initialProfile: Profile = {
  name: 'Alex Rivera',
  email: 'alex.rivera@example.com',
  resumeText:
    'I build internal tools for operations teams. Three years with React and Python, mostly forms, queues, and the boring screens people use all day. I want a role that pays at least what I make now and does not treat night and weekend coverage as a personality.',
  skills: ['TypeScript', 'React', 'Python', 'SQL', 'REST APIs'],
  education: 'B.S. Computer Science, City College of New York, 2022',
  workExperience: 'Product engineer, Lumen Desk (2023–now). Support tools for a night dispatch team.',
  minimumSalary: 95000,
  workArrangement: 'Hybrid',
  minimumMatchScore: 75,
  workplaceNotes: 'Predictable hours. No unpaid on-call. A manager who has done the job.',
}

export const jobs: Job[] = [
  {
    id: 'harborline',
    title: 'Product engineer, rider tools',
    company: 'Harborline Transit',
    industry: 'Public transit software',
    location: 'Portland, OR',
    state: 'OR',
    salary: 118000,
    requiredSkills: ['TypeScript', 'React', 'SQL', 'Testing'],
    description:
      'Harborline builds the screens dispatchers use when a bus is late. This role owns the rider-alert editor: a form-heavy app used on the night desk. You will sit with dispatchers once a month and ship what they circled in pen.',
    matchScore: 91,
    resumeScore: 86,
    companyScore: 82,
    companySummary:
      'Dispatchers describe a quiet office, posted schedules, and a union contract that keeps on-call paid. Salary postings match the floor you set.',
    strengths: ['Posted schedules', 'Paid on-call', 'People who use the software sit nearby'],
    concerns: ['Hiring is slow. Two reviewers mentioned a six-week loop.'],
    failedCriteria: [],
    autoApplyEligible: true,
    matchedSkills: ['TypeScript', 'React', 'SQL'],
    missingSkills: ['Testing'],
    learning: [
      {
        skill: 'Testing',
        title: 'Testing Library: queries that resemble the screen',
        url: 'https://testing-library.com/docs/queries/about/',
      },
    ],
    tailoredResume:
      'Lead with the Lumen Desk night-dispatch tools. Name the form queues, the SQL you wrote for late-trip reports, and the React screens operators stopped reprinting. Leave the side projects off the first page. Add a line that you are learning component tests and have not shipped a suite yet.',
  },
  {
    id: 'paper-route',
    title: 'Full-stack engineer',
    company: 'Paper Route Health',
    industry: 'Clinic operations',
    location: 'Remote',
    state: 'NY',
    salary: 104000,
    requiredSkills: ['React', 'Python', 'SQL', 'REST APIs'],
    description:
      'Paper Route replaces the clipboard at small clinics. The job is intake forms, insurance fields, and a queue of charts that did not save. Remote, with one afternoon a week on a call with clinic managers.',
    matchScore: 84,
    resumeScore: 80,
    companyScore: 77,
    companySummary:
      'Reviews mention respectful hours and a written on-call rotation. A few people wanted clearer promotion levels. Pay in the posting clears your floor.',
    strengths: ['Written on-call rotation', 'Remote without a camera-on rule'],
    concerns: ['Promotion criteria are informal.'],
    failedCriteria: [],
    autoApplyEligible: true,
    matchedSkills: ['React', 'Python', 'SQL', 'REST APIs'],
    missingSkills: [],
    learning: [],
    tailoredResume:
      'Open with intake-style forms you already ship. Mention Python services and REST in the same paragraph as the React screens, because the posting asks for both. No skill gaps to apologize for. Do not invent clinic experience.',
  },
  {
    id: 'kettle',
    title: 'Software engineer',
    company: 'Kettle & Coil',
    industry: 'Commercial kitchens',
    location: 'Chicago, IL',
    state: 'IL',
    salary: 72000,
    requiredSkills: ['React', 'Python'],
    description:
      'Kettle & Coil sells ovens to restaurants and wants a small app for warranty claims. The posting lists a salary under your floor and says "startup hours."',
    matchScore: 61,
    resumeScore: 74,
    companyScore: 48,
    companySummary:
      'Reviewers describe long weeks around trade shows and a salary band that has not moved in two years. The posting itself is under your minimum.',
    strengths: ['Small team. You would talk to customers.'],
    concerns: ['Salary under your floor', 'Reviewers flag unpaid weekend coverage'],
    failedCriteria: ['Salary is below your minimum of $95,000', 'Workplace notes conflict with unpaid weekend coverage'],
    autoApplyEligible: false,
    matchedSkills: ['React', 'Python'],
    missingSkills: [],
    learning: [],
    tailoredResume:
      'Not prepared. This posting does not clear your salary floor, so a tailored resume would only help you apply to a job you already ruled out.',
  },
  {
    id: 'sable',
    title: 'Platform engineer',
    company: 'Sable Freight',
    industry: 'Freight',
    location: 'Newark, NJ',
    state: 'NJ',
    salary: 130000,
    requiredSkills: ['Go', 'Kubernetes', 'Terraform'],
    description:
      'Sable runs a night yard in Newark. The platform role keeps the gate scanners and the Kubernetes cluster that feeds them. The posting is specific about Go and Terraform.',
    matchScore: 44,
    resumeScore: 38,
    companyScore: null,
    companySummary:
      'Insufficient data. Public reviews do not cover this team, so there is no company score. Labor notes for New Jersey are available and do not conflict with the posted wage.',
    strengths: [],
    concerns: ['Not enough employee reviews to score the workplace.'],
    failedCriteria: ['Missing required skills: Go, Kubernetes, Terraform'],
    autoApplyEligible: false,
    matchedSkills: [],
    missingSkills: ['Go', 'Kubernetes', 'Terraform'],
    learning: [
      {
        skill: 'Go',
        title: 'A Tour of Go',
        url: 'https://go.dev/tour/',
      },
      {
        skill: 'Kubernetes',
        title: 'Kubernetes documentation: concepts',
        url: 'https://kubernetes.io/docs/concepts/',
      },
    ],
    tailoredResume:
      'Do not tailor this yet. The posting requires Go, Kubernetes, and Terraform, and none of those are on your profile. Adding them would invent experience.',
  },
]

export const initialApplications: Application[] = [
  {
    id: 'app-harborline',
    jobId: 'harborline',
    status: 'pending_review',
    autofillStatus: 'ready_for_review',
    submissionStatus: 'not_submitted',
    fields: [
      { key: 'name', label: 'Full name', value: 'Alex Rivera', required: true, status: 'valid' },
      { key: 'email', label: 'Email', value: 'alex.rivera@example.com', required: true, status: 'valid' },
      { key: 'phone', label: 'Phone', value: '', required: true, status: 'manual_entry_required', reason: 'No phone number is saved on your profile.' },
      { key: 'work_auth', label: 'Work authorization', value: '', required: true, status: 'manual_entry_required', reason: 'This question is not on your profile.' },
      { key: 'years', label: 'Years of experience', value: '3', required: true, status: 'valid' },
      { key: 'portfolio', label: 'Portfolio URL', value: '', required: false, status: 'pending', reason: 'Optional. Left blank because your profile has no URL.' },
    ],
  },
]

export const initialCheckIns: CheckIn[] = [
  {
    id: 'check-1',
    dueLabel: 'Due this morning',
    status: 'pending',
    frequencyInDays: 14,
    feedback: '',
    about: 'Have you had an interview or an offer since the last note?',
  },
  {
    id: 'check-0',
    dueLabel: 'Nov 21',
    status: 'completed',
    frequencyInDays: 14,
    feedback: 'One phone screen at Harborline. No offer yet. The queue is the right kind of job.',
    about: 'Have you had an interview or an offer since the last note?',
  },
]

export function fieldsFromProfile(profile: Profile): ApplicationField[] {
  return [
    { key: 'name', label: 'Full name', value: profile.name, required: true, status: 'valid' },
    { key: 'email', label: 'Email', value: profile.email, required: true, status: 'valid' },
    {
      key: 'phone',
      label: 'Phone',
      value: '',
      required: true,
      status: 'manual_entry_required',
      reason: 'No phone number is saved on your profile.',
    },
    {
      key: 'work_auth',
      label: 'Work authorization',
      value: '',
      required: true,
      status: 'manual_entry_required',
      reason: 'This question is not on your profile.',
    },
    { key: 'years', label: 'Years of experience', value: '3', required: true, status: 'valid' },
    {
      key: 'salary',
      label: 'Salary expectation',
      value: String(profile.minimumSalary),
      required: false,
      status: 'valid',
    },
  ]
}
