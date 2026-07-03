import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { projectService } from '../services/projectService'
import { Briefcase, Plus, Clock, CheckCircle, AlertCircle, X, Loader2 } from 'lucide-react'

export default function Projects() {
  const { user } = useAuth()
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [creating, setCreating] = useState(false)
  const [createError, setCreateError] = useState('')
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    freelancer_id: '',
    deadline_days: 30,
    project_value: ''
  })

  useEffect(() => {
    loadProjects()
  }, [filter])

  const loadProjects = async () => {
    try {
      const params = filter !== 'all' ? { status: filter } : {}
      const data = await projectService.getProjects(params)
      setProjects(data)
    } catch (error) {
      console.error('Error loading projects:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleInputChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({ ...prev, [name]: value }))
  }

  const resetForm = () => {
    setFormData({
      title: '',
      description: '',
      freelancer_id: '',
      deadline_days: 30,
      project_value: ''
    })
    setCreateError('')
  }

  const handleCreateProject = async (e) => {
    e.preventDefault()
    setCreating(true)
    setCreateError('')

    try {
      const projectData = {
        title: formData.title,
        description: formData.description || null,
        freelancer_id: parseInt(formData.freelancer_id),
        deadline_days: parseInt(formData.deadline_days),
        project_value: formData.project_value ? parseFloat(formData.project_value) : null
      }

      await projectService.createProject(projectData)
      setShowCreateModal(false)
      resetForm()
      loadProjects()
    } catch (error) {
      console.error('Error creating project:', error)
      setCreateError(error.response?.data?.detail || 'Failed to create project. Please try again.')
    } finally {
      setCreating(false)
    }
  }

  const handleCloseModal = () => {
    setShowCreateModal(false)
    resetForm()
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-5 w-5 text-green-600" />
      case 'in_progress':
        return <Clock className="h-5 w-5 text-blue-600" />
      case 'disputed':
        return <AlertCircle className="h-5 w-5 text-red-600" />
      default:
        return <Clock className="h-5 w-5 text-yellow-600" />
    }
  }

  const getStatusBadge = (status) => {
    const badges = {
      pending: 'badge-warning',
      in_progress: 'badge-info',
      completed: 'badge-success',
      disputed: 'badge-danger',
      cancelled: 'badge-secondary'
    }
    return badges[status] || 'badge-warning'
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-xl text-gray-900 dark:text-gray-100">Loading projects...</div>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Projects</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-2">Manage your projects and collaborations</p>
        </div>
        {user.user_type === 'client' && (
          <button
            onClick={() => setShowCreateModal(true)}
            className="btn btn-primary flex items-center space-x-2"
          >
            <Plus className="h-5 w-5" />
            <span>New Project</span>
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="flex space-x-2 mb-6">
        <button
          onClick={() => setFilter('all')}
          className={`px-4 py-2 rounded-lg ${
            filter === 'all'
              ? 'bg-primary-600 text-white'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
          }`}
        >
          All
        </button>
        <button
          onClick={() => setFilter('pending')}
          className={`px-4 py-2 rounded-lg ${
            filter === 'pending'
              ? 'bg-primary-600 text-white'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
          }`}
        >
          Pending
        </button>
        <button
          onClick={() => setFilter('in_progress')}
          className={`px-4 py-2 rounded-lg ${
            filter === 'in_progress'
              ? 'bg-primary-600 text-white'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
          }`}
        >
          In Progress
        </button>
        <button
          onClick={() => setFilter('completed')}
          className={`px-4 py-2 rounded-lg ${
            filter === 'completed'
              ? 'bg-primary-600 text-white'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600'
          }`}
        >
          Completed
        </button>
      </div>

      {/* Projects List */}
      {projects.length > 0 ? (
        <div className="grid md:grid-cols-2 gap-6">
          {projects.map((project) => (
            <div key={project.id} className="card hover:shadow-lg transition">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center space-x-3">
                  <Briefcase className="h-8 w-8 text-primary-600" />
                  <div>
                    <h3 className="text-lg font-bold text-gray-900 dark:text-white">{project.title}</h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      ID: #{project.id}
                    </p>
                  </div>
                </div>
                <span className={`badge ${getStatusBadge(project.status)}`}>
                  {project.status}
                </span>
              </div>

              {project.description && (
                <p className="text-gray-600 dark:text-gray-400 mb-4 line-clamp-2">{project.description}</p>
              )}

              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Value:</span>
                  <span className="font-medium text-gray-900 dark:text-white">${project.project_value.toFixed(2)}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600 dark:text-gray-400">Deadline:</span>
                  <span className="font-medium text-gray-900 dark:text-white">{project.deadline_days} days</span>
                </div>
                {project.quality_rating && (
                  <div className="flex items-center justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Quality:</span>
                    <span className="font-medium text-gray-900 dark:text-white">⭐ {project.quality_rating.toFixed(1)}</span>
                  </div>
                )}
                {project.communication_rating && (
                  <div className="flex items-center justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Communication:</span>
                    <span className="font-medium text-gray-900 dark:text-white">💬 {project.communication_rating.toFixed(1)}</span>
                  </div>
                )}
              </div>

              <div className="mt-4 pt-4 border-t dark:border-gray-700 flex items-center justify-between">
                <div className="text-xs text-gray-500 dark:text-gray-400">
                  Created: {new Date(project.created_at).toLocaleDateString()}
                </div>
                {project.status === 'pending' && user.id === project.freelancer_id && (
                  <button className="text-sm btn btn-primary">
                    Start Project
                  </button>
                )}
                {project.status === 'in_progress' && user.id === project.freelancer_id && (
                  <button className="text-sm btn btn-primary">
                    Complete
                  </button>
                )}
                {project.status === 'completed' && user.id === project.client_id && !project.quality_rating && (
                  <button className="text-sm btn btn-primary">
                    Rate Project
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card text-center py-16">
          <Briefcase className="h-16 w-16 text-gray-400 dark:text-gray-500 mx-auto mb-4" />
          <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">No Projects Found</h3>
          <p className="text-gray-600 dark:text-gray-400 mb-6">
            {filter === 'all'
              ? 'You haven\'t created or been assigned to any projects yet.'
              : `No ${filter} projects at the moment.`}
          </p>
          {user.user_type === 'client' && (
            <button onClick={() => setShowCreateModal(true)} className="btn btn-primary">
              Create Your First Project
            </button>
          )}
        </div>
      )}

      {/* Create Project Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-lg p-6 max-w-lg w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Create New Project</h2>
              <button
                onClick={handleCloseModal}
                className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
              >
                <X className="h-6 w-6" />
              </button>
            </div>

            {createError && (
              <div className="mb-4 p-3 bg-red-100 dark:bg-red-900/30 border border-red-400 dark:border-red-800 text-red-700 dark:text-red-300 rounded">
                {createError}
              </div>
            )}

            <form onSubmit={handleCreateProject} className="space-y-4">
              {/* Title */}
              <div>
                <label htmlFor="title" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Project Title <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  id="title"
                  name="title"
                  value={formData.title}
                  onChange={handleInputChange}
                  required
                  minLength={5}
                  maxLength={200}
                  placeholder="Enter project title (min 5 characters)"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              {/* Description */}
              <div>
                <label htmlFor="description" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Description
                </label>
                <textarea
                  id="description"
                  name="description"
                  value={formData.description}
                  onChange={handleInputChange}
                  rows={3}
                  maxLength={2000}
                  placeholder="Describe the project requirements..."
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              {/* Freelancer ID */}
              <div>
                <label htmlFor="freelancer_id" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Freelancer ID <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  id="freelancer_id"
                  name="freelancer_id"
                  value={formData.freelancer_id}
                  onChange={handleInputChange}
                  required
                  min={1}
                  placeholder="Enter freelancer's user ID"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">Enter the ID of the freelancer to assign this project to</p>
              </div>

              {/* Deadline Days */}
              <div>
                <label htmlFor="deadline_days" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Deadline (Days) <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  id="deadline_days"
                  name="deadline_days"
                  value={formData.deadline_days}
                  onChange={handleInputChange}
                  required
                  min={1}
                  max={365}
                  placeholder="Number of days to complete"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
              </div>

              {/* Budget (Optional) */}
              <div>
                <label htmlFor="project_value" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Budget ($) <span className="text-gray-400 font-normal">(Optional)</span>
                </label>
                <input
                  type="number"
                  id="project_value"
                  name="project_value"
                  value={formData.project_value}
                  onChange={handleInputChange}
                  min={0}
                  max={1000000}
                  step="0.01"
                  placeholder="Enter project budget"
                  className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">Leave empty if budget is not determined yet</p>
              </div>

              {/* Buttons */}
              <div className="flex space-x-3 pt-4">
                <button
                  type="button"
                  onClick={handleCloseModal}
                  className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 transition"
                  disabled={creating}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="flex-1 btn btn-primary flex items-center justify-center space-x-2"
                >
                  {creating ? (
                    <>
                      <Loader2 className="h-5 w-5 animate-spin" />
                      <span>Creating...</span>
                    </>
                  ) : (
                    <>
                      <Plus className="h-5 w-5" />
                      <span>Create Project</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
