import { defineStore } from 'pinia'
import api from '../services/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    access: localStorage.getItem('taskflow_access') || '',
    refresh: localStorage.getItem('taskflow_refresh') || '',
    user: JSON.parse(localStorage.getItem('taskflow_user') || 'null'),
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.access),
    isAdmin: (state) => ['admin'].includes(state.user?.role),
  },
  actions: {
    async login(username, password) {
      const { data } = await api.post('/auth/token/', { username, password })
      this.access = data.access
      this.refresh = data.refresh
      this.user = data.user
      localStorage.setItem('taskflow_access', data.access)
      localStorage.setItem('taskflow_refresh', data.refresh)
      localStorage.setItem('taskflow_user', JSON.stringify(data.user))
    },
    async loadMe() {
      const { data } = await api.get('/auth/me/')
      this.user = data
      localStorage.setItem('taskflow_user', JSON.stringify(data))
    },
    logout() {
      this.access = ''
      this.refresh = ''
      this.user = null
      for (const key of ['taskflow_access', 'taskflow_refresh', 'taskflow_user']) localStorage.removeItem(key)
    },
  },
})