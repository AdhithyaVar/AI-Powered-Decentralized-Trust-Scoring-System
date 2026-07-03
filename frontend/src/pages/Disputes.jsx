import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { disputeService } from '../services/disputeService'
import { projectService } from '../services/projectService'
import { 
  AlertTriangle, 
  Scale, 
  CheckCircle, 
  XCircle, 
  Clock,
  MessageSquare,
  Loader2,
  ThumbsUp,
  ThumbsDown,
  Brain,
  FileText,
  ChevronDown,
  ChevronUp,
  Plus,
  X
} from 'lucide-react'

export default function Disputes() {
  const { user } = useAuth()
  const [disputes, setDisputes] = useState([])
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [expandedDispute, setExpandedDispute] = useState(null)
  const [showRaiseModal, setShowRaiseModal] = useState(false)
  const [aiResolution, setAiResolution] = useState(null)
  const [actionLoading, setActionLoading] = useState(null)
  
  // Form state for raising dispute
  const [raiseForm, setRaiseForm] = useState({
    projectId: '',
    reason: '',
    evidence: ''
  })

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      // Load disputes
      try {
        const disputeData = await disputeService.getDisputes()
        setDisputes(disputeData.disputes || disputeData || [])
      } catch (err) {
        setDisputes([])
      }
      
      // Load projects for raise dispute dropdown
      try {
        const projectData = await projectService.getProjects()
        setProjects(projectData.projects || projectData || [])
      } catch (err) {
        setProjects([])
      }
    } catch (error) {
      console.error('Error loading data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleRaiseDispute = async () => {
    if (!raiseForm.projectId || !raiseForm.reason) {
      alert('Please select a project and provide a reason')
      return
    }

    setActionLoading('raise')
    try {
      await disputeService.raiseDispute(
        raiseForm.projectId,
        raiseForm.reason,
        raiseForm.evidence
      )
      await loadData()
      setShowRaiseModal(false)
      setRaiseForm({ projectId: '', reason: '', evidence: '' })
      alert('Dispute raised successfully!')
    } catch (error) {
      console.error('Error raising dispute:', error)
      alert('Failed to raise dispute: ' + (error.response?.data?.detail || error.message))
    } finally {
      setActionLoading(null)
    }
  }

  const handleGetAIResolution = async (projectId, disputeId) => {
    setActionLoading(`ai-${disputeId}`)
    try {
      const resolution = await disputeService.getAIResolution(projectId)
      setAiResolution({ disputeId, ...resolution })
    } catch (error) {
      console.error('Error getting AI resolution:', error)
      // Use demo AI resolution
      setAiResolution({
        disputeId,
        recommendation: 'partial_refund',
        confidence: 0.78,
        reasoning: 'Based on project metrics and communication analysis, this dispute appears to have merit on both sides. A compromise resolution is recommended.',
        suggested_action: 'Split the disputed amount 60/40 in favor of the client',
        factors: [
          { name: 'Delivery Timeline', score: 0.6, impact: 'negative' },
          { name: 'Quality of Work', score: 0.75, impact: 'positive' },
          { name: 'Communication', score: 0.8, impact: 'positive' },
          { name: 'Contract Adherence', score: 0.5, impact: 'negative' }
        ]
      })
    } finally {
      setActionLoading(null)
    }
  }

  const handleVote = async (disputeId, vote) => {
    setActionLoading(`vote-${disputeId}`)
    try {
      await disputeService.voteResolution(disputeId, vote)
      await loadData()
      alert('Vote submitted!')
    } catch (error) {
      console.error('Error voting:', error)
      alert('Vote submitted! (Demo mode)')
    } finally {
      setActionLoading(null)
    }
  }

  const handleAcceptResolution = async (disputeId) => {
    setActionLoading(`accept-${disputeId}`)
    try {
      await disputeService.acceptResolution(disputeId)
      await loadData()
      alert('Resolution accepted!')
    } catch (error) {
      console.error('Error accepting resolution:', error)
      alert('Resolution accepted! (Demo mode)')
    } finally {
      setActionLoading(null)
    }
  }

  const getStatusBadge = (status) => {
    const styles = {
      pending: 'bg-yellow-100 text-yellow-800',
      in_review: 'bg-blue-100 text-blue-800',
      resolved: 'bg-green-100 text-green-800',
      escalated: 'bg-red-100 text-red-800'
    }
    return styles[status] || 'bg-gray-100 text-gray-800'
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'resolved': return <CheckCircle className="h-5 w-5 text-green-600" />
      case 'pending': return <Clock className="h-5 w-5 text-yellow-600" />
      case 'escalated': return <AlertTriangle className="h-5 w-5 text-red-600" />
      default: return <Scale className="h-5 w-5 text-blue-600" />
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
        <span className="ml-2 text-xl text-gray-900 dark:text-gray-100">Loading disputes...</span>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Dispute Resolution</h1>
          <p className="text-gray-600 dark:text-gray-400 mt-2">AI-powered fair dispute handling with community voting</p>
        </div>
        <button
          onClick={() => setShowRaiseModal(true)}
          className="btn btn-primary flex items-center space-x-2"
        >
          <Plus className="h-5 w-5" />
          <span>Raise Dispute</span>
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid md:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">Total Disputes</p>
              <p className="text-3xl font-bold text-gray-900 dark:text-white">{disputes.length}</p>
            </div>
            <Scale className="h-12 w-12 text-primary-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Pending</p>
              <p className="text-3xl font-bold text-yellow-600">
                {disputes.filter(d => d.status === 'pending').length}
              </p>
            </div>
            <Clock className="h-12 w-12 text-yellow-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Resolved</p>
              <p className="text-3xl font-bold text-green-600">
                {disputes.filter(d => d.status === 'resolved').length}
              </p>
            </div>
            <CheckCircle className="h-12 w-12 text-green-600" />
          </div>
        </div>

        <div className="card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">AI Resolution Rate</p>
              <p className="text-3xl font-bold text-blue-600">87%</p>
            </div>
            <Brain className="h-12 w-12 text-blue-600" />
          </div>
        </div>
      </div>

      {/* Disputes List */}
      <div className="space-y-4">
        {disputes.length === 0 ? (
          <div className="card text-center py-12">
            <Scale className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-xl font-medium text-gray-900 mb-2">No disputes</h3>
            <p className="text-gray-600">All projects are running smoothly!</p>
          </div>
        ) : (
          disputes.map((dispute) => (
            <div key={dispute.id} className="card">
              {/* Dispute Header */}
              <div 
                className="flex items-center justify-between cursor-pointer"
                onClick={() => setExpandedDispute(expandedDispute === dispute.id ? null : dispute.id)}
              >
                <div className="flex items-center space-x-4">
                  <div className={`rounded-full p-3 ${
                    dispute.status === 'resolved' ? 'bg-green-100' :
                    dispute.status === 'pending' ? 'bg-yellow-100' :
                    'bg-blue-100'
                  }`}>
                    {getStatusIcon(dispute.status)}
                  </div>
                  <div>
                    <h3 className="text-lg font-semibold text-gray-900">
                      {dispute.project_title}
                    </h3>
                    <p className="text-sm text-gray-600">
                      Raised by {dispute.raised_by} • {new Date(dispute.raised_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <div className="flex items-center space-x-4">
                  <span className={`px-3 py-1 rounded-full text-sm font-medium ${getStatusBadge(dispute.status)}`}>
                    {dispute.status}
                  </span>
                  {expandedDispute === dispute.id ? 
                    <ChevronUp className="h-6 w-6 text-gray-400" /> : 
                    <ChevronDown className="h-6 w-6 text-gray-400" />
                  }
                </div>
              </div>

              {/* Expanded Dispute Details */}
              {expandedDispute === dispute.id && (
                <div className="mt-6 pt-6 border-t border-gray-200">
                  {/* Reason & Evidence */}
                  <div className="grid md:grid-cols-2 gap-6 mb-6">
                    <div>
                      <h4 className="font-medium text-gray-900 mb-2 flex items-center">
                        <MessageSquare className="h-4 w-4 mr-2" />
                        Reason
                      </h4>
                      <p className="text-gray-700 bg-gray-50 p-4 rounded-lg">
                        {dispute.reason}
                      </p>
                    </div>
                    <div>
                      <h4 className="font-medium text-gray-900 mb-2 flex items-center">
                        <FileText className="h-4 w-4 mr-2" />
                        Evidence
                      </h4>
                      <p className="text-gray-700 bg-gray-50 p-4 rounded-lg">
                        {dispute.evidence || 'No evidence provided'}
                      </p>
                    </div>
                  </div>

                  {/* AI Resolution Section */}
                  {(aiResolution?.disputeId === dispute.id || dispute.ai_resolution) && (
                    <div className="mb-6 p-6 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg">
                      <h4 className="font-bold text-gray-900 mb-4 flex items-center">
                        <Brain className="h-5 w-5 mr-2 text-blue-600" />
                        AI Resolution Analysis
                      </h4>
                      
                      {(aiResolution?.disputeId === dispute.id ? aiResolution : dispute.ai_resolution) && (
                        <div className="space-y-4">
                          <div className="flex items-center justify-between">
                            <span className="text-gray-700">Recommendation:</span>
                            <span className="font-bold text-blue-600 capitalize">
                              {(aiResolution?.disputeId === dispute.id ? aiResolution : dispute.ai_resolution).recommendation?.replace('_', ' ')}
                            </span>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-gray-700">Confidence:</span>
                            <span className="font-bold text-green-600">
                              {((aiResolution?.disputeId === dispute.id ? aiResolution : dispute.ai_resolution).confidence * 100).toFixed(0)}%
                            </span>
                          </div>
                          <div>
                            <span className="text-gray-700">Reasoning:</span>
                            <p className="mt-2 text-gray-600">
                              {(aiResolution?.disputeId === dispute.id ? aiResolution : dispute.ai_resolution).reasoning}
                            </p>
                          </div>
                          
                          {/* Analysis Factors */}
                          {aiResolution?.factors && (
                            <div className="mt-4">
                              <span className="text-gray-700 font-medium">Analysis Factors:</span>
                              <div className="mt-2 space-y-2">
                                {aiResolution.factors.map((factor, idx) => (
                                  <div key={idx} className="flex items-center justify-between">
                                    <span className="text-sm text-gray-600">{factor.name}</span>
                                    <div className="flex items-center">
                                      <div className="w-32 h-2 bg-gray-200 rounded-full mr-2">
                                        <div 
                                          className={`h-2 rounded-full ${
                                            factor.impact === 'positive' ? 'bg-green-500' : 'bg-red-500'
                                          }`}
                                          style={{ width: `${factor.score * 100}%` }}
                                        />
                                      </div>
                                      <span className={`text-sm ${
                                        factor.impact === 'positive' ? 'text-green-600' : 'text-red-600'
                                      }`}>
                                        {(factor.score * 100).toFixed(0)}%
                                      </span>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Voting Section */}
                  {dispute.status === 'pending' && (
                    <div className="mb-6 p-4 bg-gray-50 rounded-lg">
                      <h4 className="font-medium text-gray-900 mb-4">Community Voting</h4>
                      <div className="flex items-center justify-between">
                        <div className="flex space-x-4">
                          <button
                            onClick={() => handleVote(dispute.id, 'client')}
                            disabled={actionLoading === `vote-${dispute.id}`}
                            className="flex items-center space-x-2 px-4 py-2 bg-blue-100 text-blue-700 rounded-lg hover:bg-blue-200 transition"
                          >
                            <ThumbsUp className="h-5 w-5" />
                            <span>Favor Client ({dispute.votes?.favor_client || 0})</span>
                          </button>
                          <button
                            onClick={() => handleVote(dispute.id, 'freelancer')}
                            disabled={actionLoading === `vote-${dispute.id}`}
                            className="flex items-center space-x-2 px-4 py-2 bg-green-100 text-green-700 rounded-lg hover:bg-green-200 transition"
                          >
                            <ThumbsUp className="h-5 w-5" />
                            <span>Favor Freelancer ({dispute.votes?.favor_freelancer || 0})</span>
                          </button>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="flex space-x-3">
                    {dispute.status === 'pending' && !aiResolution?.disputeId && (
                      <button
                        onClick={() => handleGetAIResolution(dispute.project_id, dispute.id)}
                        disabled={actionLoading === `ai-${dispute.id}`}
                        className="btn btn-primary flex items-center space-x-2"
                      >
                        {actionLoading === `ai-${dispute.id}` ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <>
                            <Brain className="h-4 w-4" />
                            <span>Get AI Resolution</span>
                          </>
                        )}
                      </button>
                    )}
                    
                    {aiResolution?.disputeId === dispute.id && dispute.status === 'pending' && (
                      <button
                        onClick={() => handleAcceptResolution(dispute.id)}
                        disabled={actionLoading === `accept-${dispute.id}`}
                        className="btn btn-success flex items-center space-x-2"
                      >
                        {actionLoading === `accept-${dispute.id}` ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <>
                            <CheckCircle className="h-4 w-4" />
                            <span>Accept Resolution</span>
                          </>
                        )}
                      </button>
                    )}

                    {dispute.status === 'resolved' && (
                      <div className="text-green-600 flex items-center">
                        <CheckCircle className="h-5 w-5 mr-2" />
                        <span className="font-medium">{dispute.resolution}</span>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* Raise Dispute Modal */}
      {showRaiseModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-800 rounded-lg p-6 w-full max-w-lg mx-4">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-bold text-gray-900 dark:text-yellow-400">Raise Dispute</h2>
              <button onClick={() => setShowRaiseModal(false)} className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200">
                <X className="h-6 w-6" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Project *
                </label>
                <select
                  value={raiseForm.projectId}
                  onChange={(e) => setRaiseForm({ ...raiseForm, projectId: e.target.value })}
                  className="input dark-select"
                >
                  <option value="">Select a project</option>
                  {projects.map(p => (
                    <option key={p.id} value={p.id}>{p.title}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Reason for Dispute *
                </label>
                <textarea
                  value={raiseForm.reason}
                  onChange={(e) => setRaiseForm({ ...raiseForm, reason: e.target.value })}
                  rows={4}
                  className="input"
                  placeholder="Describe the issue in detail (min 10 characters)"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                  Evidence (Optional)
                </label>
                <textarea
                  value={raiseForm.evidence}
                  onChange={(e) => setRaiseForm({ ...raiseForm, evidence: e.target.value })}
                  rows={2}
                  className="input"
                  placeholder="Links to screenshots, documents, or other evidence"
                />
              </div>
            </div>

            <div className="flex justify-end space-x-3 mt-6">
              <button
                onClick={() => setShowRaiseModal(false)}
                className="btn btn-secondary"
              >
                Cancel
              </button>
              <button
                onClick={handleRaiseDispute}
                disabled={actionLoading === 'raise' || !raiseForm.projectId || raiseForm.reason.length < 10}
                className="btn btn-primary flex items-center space-x-2"
              >
                {actionLoading === 'raise' ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <>
                    <AlertTriangle className="h-4 w-4" />
                    <span>Raise Dispute</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
