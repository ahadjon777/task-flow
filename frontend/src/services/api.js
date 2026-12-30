import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
  timeout: 20000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('taskflow_access')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original?._retry && localStorage.getItem('taskflow_refresh')) {
      original._retry = true
      try {
        const { data } = await axios.post(
          `${api.defaults.baseURL}/auth/token/refresh/`,
          { refresh: localStorage.getItem('taskflow_refresh') },
        )
        localStorage.setItem('taskflow_access', data.access)
        original.headers.Authorization = `Bearer ${data.access}`
        return api(original)
      } catch {
        localStorage.removeItem('taskflow_access')
        localStorage.removeItem('taskflow_refresh')
        localStorage.removeItem('taskflow_user')
        window.location.assign('/login')
      }
    }
    return Promise.reject(error)
  },
)

export default api