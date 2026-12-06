# Job Overnight frontend

React desk that follows the backend that is actually mounted.

- Stored resume: PDF checks match `POST /api/resume/profile` (PDF only, 5 MB, `%PDF-` header). Save and delete match the stored profile. Analyze uses the same score categories as resume analysis.
- Compare: paste a posting, same result shape as `POST /api/resume/profile/compare`. No company score and no auto-apply gate, because those routes are not mounted.
- Applications: tracked the way `/api/applications` tracks them. Confirm means you already submitted on the company site. A draft cannot be confirmed.
- Check-ins: a note is accepted only when the check-in status is `sent`. Frequency must be 1 to 365 days.

Session data only. The API is not called from this app yet.

## Run

```bash
npm install
npm run dev
```
