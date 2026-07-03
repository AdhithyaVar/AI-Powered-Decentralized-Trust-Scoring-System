import api from './api'

export const projectService = {
  async createProject(projectData) {
    const response = await api.post('/api/projects/', projectData)
    return response.data
  },

  async getProjects(params = {}) {
    const response = await api.get('/api/projects/', { params })
    return response.data
  },

  async getProject(projectId) {
    const response = await api.get(`/api/projects/${projectId}`)
    return response.data
  },

  async updateProject(projectId, data) {
    const response = await api.put(`/api/projects/${projectId}`, data)
    return response.data
  },

  async startProject(projectId) {
    const response = await api.post(`/api/projects/${projectId}/start`)
    return response.data
  },

  async completeProject(projectId) {
    const response = await api.post(`/api/projects/${projectId}/complete`)
    return response.data
  },

  async rateProject(projectId, qualityRating, communicationRating) {
    const response = await api.post(`/api/projects/${projectId}/rate`, null, {
      params: { quality_rating: qualityRating, communication_rating: communicationRating }
    })
    return response.data
  }
}
