import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const authStorage = localStorage.getItem('auth-storage')
  if (authStorage) {
    const { state } = JSON.parse(authStorage)
    if (state?.token) {
      config.headers.Authorization = `Bearer ${state.token}`
    }
  }
  return config
})

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth-storage')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api

// Types
export interface User {
  id: number
  email: string
  nickname?: string
  avatar?: string
}

export interface Video {
  id: number
  filename: string
  original_name: string
  size: number
  duration?: number
  width?: number
  height?: number
  created_at: string
}

export interface Segment {
  start: number
  end: number
}

export interface BallPosition {
  x: number
  y: number
  radius: number
  confidence: number
  frame_index: number
  timestamp: number
}

export interface DebugInfo {
  extract_fps: number
  batch_size: number
  max_size: number
  detector: string
  total_frames_processed: number
  min_rally_gap: number
  min_rally_duration: number
  max_rally_duration: number
}

export interface AnalyzeResult {
  segments: Segment[]
  duration: number
  total_rallies: number
  message: string
  ball_positions?: BallPosition[]
  debug_info?: DebugInfo
}

export interface ClipData {
  id: number
  video_id: number
  status: 'pending' | 'processing' | 'completed' | 'failed'
  filename?: string
  segments: Segment[]
  error_message?: string
}

// Auth API
export const authAPI = {
  sendCode: (email: string, codeType: string = 'register') =>
    api.post<{ message: string }>('/auth/send-code', { email, code_type: codeType }),

  register: (email: string, password: string, nickname?: string, verifyCode?: string) =>
    api.post<{ access_token: string; user: User }>('/auth/register', {
      email,
      password,
      nickname,
      verify_code: verifyCode
    }),

  login: (email: string, password: string) =>
    api.post<{ access_token: string; user: User }>('/auth/login', { email, password }),

  getMe: () => api.get<User>('/auth/me'),
}

// Video API
export const videoAPI = {
  upload: async (file: File, onProgress?: (progress: number) => void) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post<Video>('/videos/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (e.total && onProgress) {
          onProgress(Math.round((e.loaded * 100) / e.total))
        }
      },
    })
  },

  list: () => api.get<{ videos: Video[] }>('/videos'),

  get: (id: number) => api.get<Video>(`/videos/${id}`),

  delete: (id: number) => api.delete(`/videos/${id}`),

  analyze: (id: number, debug: boolean = false) =>
    api.post<AnalyzeResult>(`/videos/${id}/analyze${debug ? '?debug=true' : ''}`),

  getStreamUrl: (id: number) => {
    // 从 localStorage 获取 token 并作为 query 参数传递
    // 这样视频播放器 (ReactPlayer) 可以无需 Authorization header 访问
    const authStorage = localStorage.getItem('auth-storage')
    let token = ''
    if (authStorage) {
      try {
        const { state } = JSON.parse(authStorage)
        token = state?.token || ''
      } catch {
        // ignore
      }
    }
    return `/api/videos/${id}/stream${token ? `?token=${token}` : ''}`
  },
}

// Clip API
export const clipAPI = {
  create: (videoId: number, segments: Segment[]) =>
    api.post<ClipData>('/clips/create', { video_id: videoId, segments }),

  get: (id: number) => api.get<ClipData>(`/clips/${id}`),

  getDownloadUrl: (id: number) => {
    // 从 localStorage 获取 token 并作为 query 参数传递
    const authStorage = localStorage.getItem('auth-storage')
    let token = ''
    if (authStorage) {
      try {
        const { state } = JSON.parse(authStorage)
        token = state?.token || ''
      } catch {
        // ignore
      }
    }
    return `/api/clips/${id}/download${token ? `?token=${token}` : ''}`
  },
}

// Debug API (only available in DEBUG mode)
export interface DetectionResult {
  filename: string
  detections: Array<{
    x: number
    y: number
    radius: number
    confidence: number
  }>
  annotated_image?: string
  error?: string
}

export interface BatchDetectionResponse {
  results: DetectionResult[]
  model_info: {
    model_path: string
    model_exists: boolean
    confidence_threshold: number
  }
  total_detections: number
}

export const debugAPI = {
  getStatus: () => api.get<{ debug: boolean; model_exists: boolean }>('/debug/status'),

  detectImages: async (files: File[], confidence: number = 0.3) => {
    const formData = new FormData()
    files.forEach((file) => {
      formData.append('files', file)
    })
    formData.append('confidence', confidence.toString())

    return api.post<BatchDetectionResponse>('/debug/detect-images', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}
