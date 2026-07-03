import api from './api'

export const trustService = {
  async calculateTrustScore(userId) {
    const response = await api.post(`/api/trust-scores/calculate/${userId}`)
    return response.data
  },

  async getLatestTrustScore(userId) {
    const response = await api.get(`/api/trust-scores/${userId}/latest`)
    return response.data
  },

  async getTrustScoreHistory(userId, limit = 10) {
    const response = await api.get(`/api/trust-scores/${userId}/history`, {
      params: { limit }
    })
    return response.data
  },

  async getTrustTrend(userId) {
    const response = await api.get(`/api/trust-scores/${userId}/trend`)
    return response.data
  },

  async getLeaderboard(userType, limit = 10) {
    const response = await api.get('/api/trust-scores/leaderboard', {
      params: { user_type: userType, limit }
    })
    return response.data
  }
}
