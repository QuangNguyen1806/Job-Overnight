# Job Overnight frontend

React (Vite + TypeScript) desk for reviewing applications that were scored and filled overnight.

Session mock data only. Nothing calls the backend yet.

## Run

```bash
npm install
npm run dev
```

## Screens

- `/` — forms waiting from last night, and jobs on hold
- `/jobs` and `/jobs/:id` — match, resume, and company scores, skill gaps, tailored resume
- `/applications` and `/applications/:id` — fill missing fields, approve, then send
- `/profile` — the only facts auto-fill is allowed to use
- `/check-ins` — schedule and a note about interviews or offers
