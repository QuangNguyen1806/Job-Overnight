export type Profile = {
  name: string
  email: string
  skills: string[]
  resumeSnippet: string
  minimumSalary: number
  workPreference: string
  minimumMatchScore: number
}

export type Job = {
  id: string
  title: string
  company: string
  location: string
  salary: number
  requiredSkills: string[]
  description: string
  matchScore: number
  resumeScore: number
  companyScore: number
  failedCriteria: string[]
  autoApplyEligible: boolean
}

export type ApplicationField = {
  fieldName: string
  value: string
  required: boolean
  validationStatus: 'filled' | 'needs_review' | 'missing'
}

export type Application = {
  id: string
  jobId: string
  jobTitle: string
  company: string
  status: 'draft' | 'ready_for_review' | 'submitted'
  autofillStatus: 'pending' | 'complete' | 'failed'
  fields: ApplicationField[]
}

export const mockProfile: Profile = {
  name: 'Alex Rivera',
  email: 'alex.rivera@example.com',
  skills: ['TypeScript', 'React', 'Python', 'SQL', 'REST APIs'],
  resumeSnippet:
    'Full-stack developer with 3 years building web apps. Experience with React, FastAPI, and Postgres. Looking for roles with clear growth and fair pay.',
  minimumSalary: 85000,
  workPreference: 'Hybrid',
  minimumMatchScore: 75,
}

export const mockJobs: Job[] = [
  {
    id: '1',
    title: 'Frontend Engineer',
    company: 'Northwind Labs',
    location: 'Austin, TX',
    salary: 110000,
    requiredSkills: ['TypeScript', 'React', 'CSS', 'Testing'],
    description:
      'Build product UI for an internal tools suite. Collaborate with design and backend on job-seeker workflows.',
    matchScore: 88,
    resumeScore: 84,
    companyScore: 79,
    failedCriteria: [],
    autoApplyEligible: true,
  },
  {
    id: '2',
    title: 'Full Stack Developer',
    company: 'Harbor Analytics',
    location: 'Remote',
    salary: 98000,
    requiredSkills: ['React', 'Python', 'SQL', 'Docker'],
    description:
      'Own features end-to-end across React and Python services for a data product.',
    matchScore: 76,
    resumeScore: 72,
    companyScore: 81,
    failedCriteria: [],
    autoApplyEligible: true,
  },
  {
    id: '3',
    title: 'Platform Engineer',
    company: 'Cedar Systems',
    location: 'New York, NY',
    salary: 70000,
    requiredSkills: ['Kubernetes', 'Go', 'Terraform', 'AWS'],
    description:
      'Maintain CI/CD and cloud infrastructure for customer-facing APIs.',
    matchScore: 52,
    resumeScore: 41,
    companyScore: 68,
    failedCriteria: ['Below minimum salary', 'Missing required skills: Kubernetes, Go, Terraform'],
    autoApplyEligible: false,
  },
]

export const mockApplications: Application[] = [
  {
    id: 'a1',
    jobId: '1',
    jobTitle: 'Frontend Engineer',
    company: 'Northwind Labs',
    status: 'ready_for_review',
    autofillStatus: 'complete',
    fields: [
      { fieldName: 'Full name', value: 'Alex Rivera', required: true, validationStatus: 'filled' },
      { fieldName: 'Email', value: 'alex.rivera@example.com', required: true, validationStatus: 'filled' },
      { fieldName: 'Years of experience', value: '3', required: true, validationStatus: 'filled' },
      { fieldName: 'Portfolio URL', value: '', required: false, validationStatus: 'missing' },
      { fieldName: 'Work authorization', value: '', required: true, validationStatus: 'needs_review' },
    ],
  },
  {
    id: 'a2',
    jobId: '2',
    jobTitle: 'Full Stack Developer',
    company: 'Harbor Analytics',
    status: 'draft',
    autofillStatus: 'pending',
    fields: [
      { fieldName: 'Full name', value: 'Alex Rivera', required: true, validationStatus: 'filled' },
      { fieldName: 'Email', value: 'alex.rivera@example.com', required: true, validationStatus: 'filled' },
    ],
  },
  {
    id: 'a3',
    jobId: '1',
    jobTitle: 'Frontend Engineer',
    company: 'Northwind Labs',
    status: 'submitted',
    autofillStatus: 'complete',
    fields: [
      { fieldName: 'Full name', value: 'Alex Rivera', required: true, validationStatus: 'filled' },
      { fieldName: 'Email', value: 'alex.rivera@example.com', required: true, validationStatus: 'filled' },
    ],
  },
]

export function getJob(id: string) {
  return mockJobs.find((job) => job.id === id)
}

export function getApplication(id: string) {
  return mockApplications.find((app) => app.id === id)
}
