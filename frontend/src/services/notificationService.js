import api from './api'

export const notificationService = {
  // Get all notifications
  async getNotifications(params = {}) {
    const response = await api.get('/api/notifications', { params })
    return response.data
  },

  // Get unread count
  async getUnreadCount() {
    const response = await api.get('/api/notifications/unread-count')
    return response.data
  },

  // Mark single notification as read
  async markAsRead(notificationId) {
    const response = await api.put(`/api/notifications/${notificationId}/read`)
    return response.data
  },

  // Mark all notifications as read
  async markAllAsRead() {
    const response = await api.put('/api/notifications/read-all')
    return response.data
  },

  // Archive notification
  async archiveNotification(notificationId) {
    const response = await api.put(`/api/notifications/${notificationId}/archive`)
    return response.data
  },

  // Delete notification
  async deleteNotification(notificationId) {
    const response = await api.delete(`/api/notifications/${notificationId}`)
    return response.data
  }
}
