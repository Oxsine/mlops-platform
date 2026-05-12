import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import DashboardPage from './pages/DashboardPage'
import ProjectsPage from './pages/ProjectsPage'
import ProjectDetailPage from './pages/ProjectDetailPage'
import ExperimentDetailPage from './pages/ExperimentDetailPage'
import ModelDetailPage from './pages/ModelDetailPage'
import LoginPage from './pages/LoginPage'
import AuditPage from './pages/AuditPage'
import TodosPage from './pages/TodosPage'

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/audit" element={<AuditPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/todos" element={<TodosPage />} />
        <Route path="/projects" element={<ProjectsPage />} />
        <Route path="/projects/:projectId" element={<ProjectDetailPage />} />
        <Route path="/projects/:projectId/experiments/:experimentId" element={<ExperimentDetailPage />} />
        <Route path="/projects/:projectId/models/:modelId" element={<ModelDetailPage />} />
      </Routes>
    </Layout>
  )
}

export default App
