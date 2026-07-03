import api from './api'

export const contractService = {
  // Get all contracts for current user
  async getContracts(params = {}) {
    const response = await api.get('/api/contracts', { params })
    return response.data
  },

  // Get single contract details
  async getContract(contractId) {
    const response = await api.get(`/api/contracts/${contractId}`)
    return response.data
  },

  // Create a new contract
  async createContract(contractData) {
    const response = await api.post('/api/contracts', contractData)
    return response.data
  },

  // Sign a contract
  async signContract(contractId, signature) {
    const response = await api.post(`/api/contracts/${contractId}/sign`, { signature })
    return response.data
  },

  // Deposit to escrow
  async depositEscrow(contractId, amount) {
    const response = await api.post(`/api/contracts/${contractId}/escrow/deposit`, { amount })
    return response.data
  },

  // Get escrow details
  async getEscrowDetails(contractId) {
    const response = await api.get(`/api/contracts/${contractId}/escrow`)
    return response.data
  },

  // Release escrow funds
  async releaseEscrow(contractId, milestoneId) {
    const response = await api.post(`/api/contracts/${contractId}/escrow/release`, { milestone_id: milestoneId })
    return response.data
  },

  // Get milestones for a contract
  async getMilestones(contractId) {
    const response = await api.get(`/api/contracts/${contractId}/milestones`)
    return response.data
  },

  // Submit milestone for review
  async submitMilestone(contractId, milestoneId, submissionData) {
    const response = await api.post(`/api/contracts/${contractId}/milestones/${milestoneId}/submit`, submissionData)
    return response.data
  },

  // Approve milestone
  async approveMilestone(contractId, milestoneId, feedback = null, qualityRating = null) {
    const response = await api.post(`/api/contracts/${contractId}/milestones/${milestoneId}/approve`, {
      feedback,
      quality_rating: qualityRating
    })
    return response.data
  },

  // Reject milestone
  async rejectMilestone(contractId, milestoneId, reason, requiredChanges) {
    const response = await api.post(`/api/contracts/${contractId}/milestones/${milestoneId}/reject`, {
      reason,
      required_changes: requiredChanges
    })
    return response.data
  },

  // Cancel contract
  async cancelContract(contractId, reason) {
    const response = await api.post(`/api/contracts/${contractId}/cancel`, { reason })
    return response.data
  },

  // Complete contract
  async completeContract(contractId) {
    const response = await api.post(`/api/contracts/${contractId}/complete`)
    return response.data
  },

  // Get contract summary/stats
  async getContractStats() {
    const response = await api.get('/api/contracts/stats')
    return response.data
  }
}
