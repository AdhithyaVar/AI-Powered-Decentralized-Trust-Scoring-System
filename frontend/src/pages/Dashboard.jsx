import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { trustService } from '../services/trustService'
import { projectService } from '../services/projectService'
import { Shield, TrendingUp, Briefcase, Award, AlertTriangle, FileText, Scale, Activity, DollarSign } from 'lucide-react'
import { Link } from 'react-router-dom'
import { LineChart, Line, AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

export default function Dashboard() {
  const { user } = useAuth()
  const { darkMode } = useTheme()
  const [trustScore, setTrustScore] = useState(null)
  const [trustHistory, setTrustHistory] = useState([])
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [calculating, setCalculating] = useState(false)

  // Chart colors for dark/light mode
  const chartColors = {
    grid: darkMode ? '#374151' : '#e5e7eb',
    text: darkMode ? '#9ca3af' : '#6b7280',
    tooltip: {
      bg: darkMode ? '#1f2937' : '#ffffff',
      border: darkMode ? '#374151' : '#e5e7eb',
      text: darkMode ? '#f3f4f6' : '#111827'
    }
  }

  useEffect(() => {
    loadDashboardData()
  }, [user])

  const loadDashboardData = async () => {
    try {
      // Load trust score
      try {
        const score = await trustService.getLatestTrustScore(user.id)
        setTrustScore(score)
      } catch (err) {
        // No trust score yet
        setTrustScore(null)
      }

      // Load trust score history
      try {
        const history = await trustService.getTrustScoreHistory(user.id, 6)
        setTrustHistory(history || [])
      } catch (err) {
        setTrustHistory([])
      }

      // Load recent projects
      const projectList = await projectService.getProjects({ limit: 5 })
      setProjects(Array.isArray(projectList) ? projectList : projectList?.projects || [])
    } catch (error) {
      console.error('Error loading dashboard:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleCalculateTrustScore = async () => {
    setCalculating(true)
    try {
      const newScore = await trustService.calculateTrustScore(user.id)
      setTrustScore(newScore)
    } catch (error) {
      console.error('Error calculating trust score:', error)
      alert('Failed to calculate trust score. Please try again.')
    } finally {
      setCalculating(false)
    }
  }

  const getScoreBadgeColor = (score) => {
    if (score >= 80) return 'badge-success'
    if (score >= 65) return 'badge-info'
    if (score >= 50) return 'badge-warning'
    return 'badge-danger'
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-xl text-gray-900 dark:text-gray-100">Loading dashboard...</div>
      </div>
    )
  }

  // Custom tooltip component for charts
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className={`p-3 rounded-lg shadow-lg border ${darkMode ? 'bg-gray-800 border-gray-700 text-gray-100' : 'bg-white border-gray-200 text-gray-900'}`}>
          <p className="font-medium">{label}</p>
          {payload.map((entry, index) => (
            <p key={index} style={{ color: entry.color }}>
              {entry.name}: {typeof entry.value === 'number' ? entry.value.toFixed(1) : entry.value}
            </p>
          ))}
        </div>
      )
    }
    return null
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          Welcome back, <span className="font-medium">{user.username}</span>!
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid md:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Trust Score</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                {trustScore ? trustScore.trust_score.toFixed(1) : 'N/A'}
              </p>
            </div>
            <Shield className="h-12 w-12 text-primary-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Projects</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">{user.total_projects}</p>
            </div>
            <Briefcase className="h-12 w-12 text-blue-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Completed</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">{user.completed_projects}</p>
            </div>
            <Award className="h-12 w-12 text-green-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Avg Rating</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">
                {user.avg_rating.toFixed(1)}
              </p>
            </div>
            <TrendingUp className="h-12 w-12 text-yellow-600" />
          </div>
        </div>
      </div>

      {/* Trust Score Card */}
      <div className="grid md:grid-cols-2 gap-6 mb-8">
        <div className="card">
          <h2 className="text-xl font-bold mb-4 flex items-center text-gray-900 dark:text-white">
            <Shield className="h-6 w-6 mr-2 text-primary-600" />
            Trust Score Details
          </h2>

          {trustScore ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Overall Score</span>
                <span className={`badge ${getScoreBadgeColor(trustScore.trust_score)}`}>
                  {trustScore.trust_score.toFixed(1)} / 100
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Category</span>
                <span className="font-medium text-gray-900 dark:text-white">{trustScore.score_category}</span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Confidence</span>
                <span className="font-medium text-gray-900 dark:text-white">{trustScore.confidence.toFixed(1)}%</span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Communication</span>
                <span className="font-medium text-gray-900 dark:text-white">
                  {trustScore.communication_score > 0 
                    ? trustScore.communication_score.toFixed(1) 
                    : 'No data'}
                </span>
              </div>

              <div className="flex items-center justify-between">
                <span className="text-gray-600 dark:text-gray-400">Fraud Risk</span>
                <span className={`badge ${
                  trustScore.fraud_risk_level === 'Unknown' ? 'badge-info' :
                  trustScore.fraud_risk_score < 25 ? 'badge-success' : 
                  trustScore.fraud_risk_score < 50 ? 'badge-warning' : 'badge-danger'
                }`}>
                  {trustScore.fraud_risk_level}
                </span>
              </div>

              {trustScore.blockchain_verified && (
                <div className="bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800 rounded-lg p-3 text-sm text-green-700 dark:text-green-300">
                  ✓ Verified on Blockchain
                </div>
              )}

              <button
                onClick={handleCalculateTrustScore}
                disabled={calculating}
                className="w-full btn btn-secondary mt-4"
              >
                {calculating ? 'Calculating...' : 'Recalculate Score'}
              </button>
            </div>
          ) : (
            <div className="text-center py-8">
              <AlertTriangle className="h-16 w-16 text-yellow-500 mx-auto mb-4" />
              <p className="text-gray-600 dark:text-gray-400 mb-4">No trust score calculated yet</p>
              <button
                onClick={handleCalculateTrustScore}
                disabled={calculating}
                className="btn btn-primary"
              >
                {calculating ? 'Calculating...' : 'Calculate Trust Score'}
              </button>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4 text-gray-900 dark:text-white">Quick Actions</h2>
          <div className="space-y-3">
            <Link to="/projects" className="block p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">View All Projects</p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Manage your projects</p>
                </div>
                <Briefcase className="h-6 w-6 text-gray-400 dark:text-gray-500" />
              </div>
            </Link>

            <Link to="/contracts" className="block p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">Smart Contracts</p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">Manage escrow & milestones</p>
                </div>
                <FileText className="h-6 w-6 text-gray-400 dark:text-gray-500" />
              </div>
            </Link>

            <Link to="/disputes" className="block p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">Dispute Resolution</p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">AI-powered fair resolution</p>
                </div>
                <Scale className="h-6 w-6 text-gray-400 dark:text-gray-500" />
              </div>
            </Link>

            <Link to="/trust-score" className="block p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">Trust Score History</p>
                  <p className="text-sm text-gray-600 dark:text-gray-400">View score trends</p>
                </div>
                <TrendingUp className="h-6 w-6 text-gray-400 dark:text-gray-500" />
              </div>
            </Link>
          </div>
        </div>
      </div>

      {/* Analytics Section */}
      <div className="grid md:grid-cols-2 gap-6 mb-8">
        {/* Trust Score Trend Chart */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4 flex items-center text-gray-900 dark:text-white">
            <Activity className="h-5 w-5 mr-2 text-primary-600" />
            Trust Score Trend
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={trustHistory.length > 0 
                  ? trustHistory.map((h, i) => ({ 
                      name: `Score ${i + 1}`, 
                      score: h.trust_score 
                    })).reverse()
                  : trustScore 
                    ? [{ name: 'Current', score: trustScore.trust_score }]
                    : [{ name: 'No Data', score: 0 }]
                }
                margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
                <XAxis dataKey="name" tick={{ fill: chartColors.text }} />
                <YAxis domain={[0, 100]} tick={{ fill: chartColors.text }} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="score" stroke="#3b82f6" fill={darkMode ? '#1d4ed8' : '#93c5fd'} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Project Status Distribution */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4 flex items-center text-gray-900 dark:text-white">
            <Briefcase className="h-5 w-5 mr-2 text-blue-600" />
            Project Status
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={(() => {
                    const completed = user.completed_projects || 0
                    const total = user.total_projects || 0
                    const inProgress = Math.max(0, total - completed)
                    if (total === 0) {
                      return [{ name: 'No Projects', value: 1, color: '#e5e7eb' }]
                    }
                    const data = []
                    if (completed > 0) data.push({ name: 'Completed', value: completed, color: '#22c55e' })
                    if (inProgress > 0) data.push({ name: 'In Progress', value: inProgress, color: '#3b82f6' })
                    return data.length > 0 ? data : [{ name: 'No Projects', value: 1, color: '#e5e7eb' }]
                  })()}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {(() => {
                    const completed = user.completed_projects || 0
                    const total = user.total_projects || 0
                    const inProgress = Math.max(0, total - completed)
                    if (total === 0) {
                      return [{ name: 'No Projects', value: 1, color: '#e5e7eb' }]
                    }
                    const data = []
                    if (completed > 0) data.push({ name: 'Completed', value: completed, color: '#22c55e' })
                    if (inProgress > 0) data.push({ name: 'In Progress', value: inProgress, color: '#3b82f6' })
                    return data.length > 0 ? data : [{ name: 'No Projects', value: 1, color: '#e5e7eb' }]
                  })().map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ color: chartColors.text }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="card mb-8">
        <h2 className="text-xl font-bold mb-4 flex items-center text-gray-900 dark:text-white">
          <TrendingUp className="h-5 w-5 mr-2 text-green-600" />
          Performance Metrics
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={[
                // L-1 Fix: all bars now use the same 0-100 percentage scale
                // on_time_delivery_rate is [0,1] → multiply by 100
                // avg_rating is [0,5]            → multiply by 20 to get 0-100
                // communication_score is already [0,100] — no conversion needed
                // trust_score is already [0,100]  — no conversion needed
                { name: 'On-Time Delivery', value: Math.round((user.on_time_delivery_rate || 0) * 100), fill: '#22c55e' },
                { name: 'Quality Rating',   value: Math.round(((user.avg_rating || 0) / 5) * 100), fill: '#3b82f6' },
                { name: 'Communication',    value: Math.round(trustScore?.communication_score || 0), fill: '#8b5cf6' },
                { name: 'Trust Score',      value: Math.round(trustScore?.trust_score || 0), fill: '#f59e0b' }
              ]}
              layout="vertical"
              margin={{ top: 5, right: 30, left: 100, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke={chartColors.grid} />
              <XAxis type="number" domain={[0, 100]} tick={{ fill: chartColors.text }} />
              <YAxis type="category" dataKey="name" tick={{ fill: chartColors.text }} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {[
                  { name: 'On-Time Delivery', fill: '#22c55e' },
                  { name: 'Quality Rating', fill: '#3b82f6' },
                  { name: 'Communication', fill: '#8b5cf6' },
                  { name: 'Trust Score', fill: '#f59e0b' }
                ].map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Projects */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white">Recent Projects</h2>
          <Link to="/projects" className="text-primary-600 hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300">
            View All →
          </Link>
        </div>

        {projects.length > 0 ? (
          <div className="space-y-3">
            {projects.map((project) => (
              <div key={project.id} className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-medium text-gray-900 dark:text-white">{project.title}</h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400">
                      {project.project_value ? `$${project.project_value.toFixed(2)} • ` : ''}{project.status}
                    </p>
                  </div>
                  <span className={`badge ${
                    project.status === 'completed' ? 'badge-success' :
                    project.status === 'in_progress' ? 'badge-info' :
                    project.status === 'disputed' ? 'badge-danger' :
                    'badge-warning'
                  }`}>
                    {project.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-center text-gray-500 dark:text-gray-400 py-8">No projects yet</p>
        )}
      </div>
    </div>
  )
}
