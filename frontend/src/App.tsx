import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import ApplicationReview from './pages/ApplicationReview'
import Applications from './pages/Applications'
import CheckIns from './pages/CheckIns'
import Home from './pages/Home'
import JobDetail from './pages/JobDetail'
import Jobs from './pages/Jobs'
import Profile from './pages/Profile'
import { DeskProvider } from './state/DeskState'

export default function App() {
  return (
    <BrowserRouter>
      <DeskProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Home />} />
            <Route path="jobs" element={<Jobs />} />
            <Route path="jobs/:id" element={<JobDetail />} />
            <Route path="applications" element={<Applications />} />
            <Route path="applications/:id" element={<ApplicationReview />} />
            <Route path="profile" element={<Profile />} />
            <Route path="check-ins" element={<CheckIns />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </DeskProvider>
    </BrowserRouter>
  )
}
