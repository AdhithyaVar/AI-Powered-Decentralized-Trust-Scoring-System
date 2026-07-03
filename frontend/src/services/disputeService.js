import api from './api'

export const disputeService = {
  // Get all disputes for current user
  async getDisputes(params = {}) {
    const response = await api.get('/api/disputes', { params })
    return response.data
  },

  // Get single dispute details
  async getDispute(disputeId) {
    const response = await api.get(`/api/disputes/${disputeId}`)
    return response.data
  },

  // Raise a new dispute
  async raiseDispute(projectId, reason, evidence = null) {
    const response = await api.post(`/api/disputes/raise/${projectId}`, null, {
      params: { reason, evidence }
    })
    return response.data
  },

  // Get AI-powered resolution suggestion
  async getAIResolution(projectId) {
    const response = await api.post(`/api/disputes/resolve/${projectId}`)
    return response.data
  },

  // Submit evidence
  async submitEvidence(disputeId, evidence) {
    const response = await api.post(`/api/disputes/${disputeId}/evidence`, evidence)
    return response.data
  },

  // Vote on dispute resolution
  async voteResolution(disputeId, vote, reason = null) {
    const response = await api.post(`/api/disputes/${disputeId}/vote`, {
      vote,
      reason
    })
    return response.data
  },

  // Accept resolution
  async acceptResolution(disputeId) {
    const response = await api.post(`/api/disputes/${disputeId}/accept`)
    return response.data
  },

  // Escalate dispute
  async escalateDispute(disputeId, reason) {
    const response = await api.post(`/api/disputes/${disputeId}/escalate`, { reason })
    return response.data
  },

  // Get dispute statistics
  async getDisputeStats() {
    const response = await api.get('/api/disputes/stats')
    return response.data
  }
}
