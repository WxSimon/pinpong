import { useState, useRef } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Upload as UploadIcon, Check, Loader2, ArrowRight, Film, Sparkles } from 'lucide-react'
import { videoAPI } from '../services/api'
import { Button } from '../components/ui/button'
import { Card, CardContent } from '../components/ui/card'
import { Progress } from '../components/ui/progress'

export default function Upload() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dragActive, setDragActive] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState('')
  const [uploaded, setUploaded] = useState(false)
  const [uploadedVideoId, setUploadedVideoId] = useState<number | null>(null)
  const [fileName, setFileName] = useState('')

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      setUploading(true)
      setProgress(0)
      setError('')
      setFileName(file.name)
      return videoAPI.upload(file, setProgress)
    },
    onSuccess: (data) => {
      setUploaded(true)
      setUploadedVideoId(data.data.id)
      setUploading(false)
      queryClient.invalidateQueries({ queryKey: ['videos'] })
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || '上传失败，请重试')
      setUploading(false)
      setProgress(0)
    },
  })

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragActive(false)
    const file = e.dataTransfer.files[0]
    if (file) {
      handleFile(file)
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      handleFile(file)
    }
  }

  const handleFile = (file: File) => {
    const ext = file.name.split('.').pop()?.toLowerCase()
    const allowedExts = ['mp4', 'mov', 'avi', 'webm', 'mkv']

    if (!allowedExts.includes(ext || '')) {
      setError(`不支持的文件格式。支持的格式: ${allowedExts.join(', ')}`)
      return
    }

    if (file.size > 10 * 1024 * 1024 * 1024) {
      setError('文件大小不能超过 10GB')
      return
    }

    uploadMutation.mutate(file)
  }

  const goToEditor = () => {
    if (uploadedVideoId) {
      navigate(`/editor/${uploadedVideoId}`)
    }
  }

  const resetUpload = () => {
    setUploaded(false)
    setUploadedVideoId(null)
    setProgress(0)
    setFileName('')
    setError('')
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div className="text-center space-y-2">
        <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 text-primary text-sm font-medium">
          <Sparkles className="w-4 h-4" />
          AI 智能识别回合
        </div>
        <h1 className="text-3xl font-bold tracking-tight">上传视频</h1>
        <p className="text-muted-foreground">
          上传乒乓球比赛视频，AI 将自动识别精彩回合
        </p>
      </div>

      {/* Upload Card */}
      <Card className="border-2 border-dashed hover:border-primary/50 transition-colors">
        <CardContent className="pt-8 pb-8">
          {error && (
            <div className="mb-6 p-4 bg-destructive/10 border border-destructive/20 text-destructive rounded-xl text-sm">
              {error}
            </div>
          )}

          {!uploaded ? (
            <div
              className={`relative rounded-xl p-8 text-center transition-all cursor-pointer ${
                dragActive
                  ? 'bg-primary/5 scale-[1.02] ring-2 ring-primary ring-offset-2'
                  : 'hover:bg-muted/50'
              }`}
              onDrop={handleDrop}
              onDragOver={(e) => {
                e.preventDefault()
                setDragActive(true)
              }}
              onDragLeave={() => setDragActive(false)}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="video/*"
                onChange={handleFileSelect}
                className="hidden"
              />

              {uploading ? (
                <div className="space-y-6 py-4">
                  {/* Pixel art style upload animation */}
                  <div className="relative w-24 h-24 mx-auto">
                    {/* Progress ring */}
                    <svg className="w-24 h-24 transform -rotate-90" viewBox="0 0 100 100">
                      <circle
                        cx="50" cy="50" r="45"
                        fill="none"
                        stroke="hsl(var(--muted))"
                        strokeWidth="8"
                      />
                      <circle
                        cx="50" cy="50" r="45"
                        fill="none"
                        stroke="hsl(var(--primary))"
                        strokeWidth="8"
                        strokeLinecap="round"
                        strokeDasharray={`${progress * 2.83} 283`}
                        className="transition-all duration-300"
                      />
                    </svg>
                    {/* Center icon */}
                    <div className="absolute inset-0 flex items-center justify-center">
                      <Film className="w-10 h-10 text-primary animate-pulse" />
                    </div>
                  </div>

                  <div className="space-y-2">
                    <p className="font-medium text-lg">正在上传...</p>
                    <p className="text-sm text-muted-foreground font-mono">{fileName}</p>
                  </div>

                  <div className="max-w-xs mx-auto space-y-2">
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">上传进度</span>
                      <span className="font-mono font-medium text-primary">{progress}%</span>
                    </div>
                    <Progress value={progress} className="h-2" />
                  </div>
                </div>
              ) : (
                <div className="space-y-6 py-4">
                  {/* Pixel art style upload icon */}
                  <div className="relative w-24 h-24 mx-auto">
                    <div className="absolute inset-0 bg-gradient-to-br from-primary/20 to-primary/5 rounded-2xl" />
                    <div className="absolute inset-0 flex items-center justify-center">
                      <div className="space-y-1">
                        {/* Pixelated upload icon */}
                        <div className="flex justify-center gap-0.5">
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                        </div>
                        <div className="flex justify-center gap-0.5">
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-4 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                        </div>
                        <div className="flex justify-center">
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                        </div>
                        <div className="flex justify-center gap-0.5">
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary/60 rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                        </div>
                        <div className="flex justify-center gap-0.5">
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                          <div className="w-2 h-2 bg-primary rounded-sm" />
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <p className="text-lg font-medium">
                      将视频文件拖到此处
                    </p>
                    <p className="text-muted-foreground">
                      或 <span className="text-primary font-medium cursor-pointer hover:underline">点击选择文件</span>
                    </p>
                  </div>

                  <div className="flex items-center justify-center gap-4 text-sm text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <Film className="w-4 h-4" />
                      MP4, MOV, AVI
                    </span>
                    <span>•</span>
                    <span>最大 10GB</span>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center space-y-6 py-4">
              {/* Success pixel art */}
              <div className="relative w-24 h-24 mx-auto">
                <div className="absolute inset-0 bg-green-100 rounded-2xl animate-pulse" />
                <div className="absolute inset-0 flex items-center justify-center">
                  <div className="w-16 h-16 bg-green-500 rounded-xl flex items-center justify-center">
                    <Check className="w-10 h-10 text-white" />
                  </div>
                </div>
                {/* Confetti pixels */}
                <div className="absolute -top-2 -left-2 w-3 h-3 bg-primary rounded-sm animate-bounce" style={{ animationDelay: '0ms' }} />
                <div className="absolute -top-1 -right-3 w-2 h-2 bg-yellow-400 rounded-sm animate-bounce" style={{ animationDelay: '100ms' }} />
                <div className="absolute -bottom-2 -right-2 w-3 h-3 bg-pink-400 rounded-sm animate-bounce" style={{ animationDelay: '200ms' }} />
                <div className="absolute -bottom-1 -left-3 w-2 h-2 bg-blue-400 rounded-sm animate-bounce" style={{ animationDelay: '150ms' }} />
              </div>

              <div className="space-y-2">
                <p className="text-xl font-bold text-green-600">上传成功！</p>
                <p className="text-muted-foreground font-mono text-sm">{fileName}</p>
              </div>

              <div className="flex gap-3 justify-center pt-2">
                <Button size="lg" onClick={goToEditor} className="gap-2">
                  <Sparkles className="w-4 h-4" />
                  开始 AI 剪辑
                  <ArrowRight className="w-4 h-4" />
                </Button>
                <Button variant="outline" size="lg" onClick={resetUpload}>
                  上传新视频
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
