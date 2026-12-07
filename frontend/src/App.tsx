
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from 'react-router-dom'

import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'

import ApplicationReview from './pages/ApplicationReview'
import Applications from './pages/Applications'
import CheckIns from './pages/CheckIns'
import Home from './pages/Home'
import Jobs from './pages/Jobs'
import Profile from './pages/Profile'
import Login from './pages/Login'
import Register from './pages/Register'

import { DeskProvider } from './state/DeskState'
import { AuthProvider } from './state/AuthState'

function AuthenticatedLayout() {
  return (
    <DeskProvider>
      <Layout />
    </DeskProvider>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>

          {/* Public routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          {/* Protected routes */}
          <Route element={<ProtectedRoute />}>
            <Route element={<AuthenticatedLayout />}>
              <Route index element={<Home />} />
              <Route path="jobs" element={<Jobs />} />
              <Route
                path="applications"
                element={<Applications />}
              />
              <Route
                path="applications/:id"
                element={<ApplicationReview />}
              />
              <Route path="profile" element={<Profile />} />
              <Route
                path="check-ins"
                element={<CheckIns />}
              />

              <Route
                path="check-ins/:checkInId"
                element={<CheckIns />}
              />
            </Route>
          </Route>

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />

        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
