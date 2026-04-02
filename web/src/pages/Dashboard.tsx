import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Plus, Trash2, Play, Clock, HardDrive, Calendar } from 'lucide-react'
import { videoAPI, type Video } from '../services/api'
import { Button } from '../components/ui/button'
import { Card, CardContent } from '../components/ui/card'
import { Badge } from '../components/ui/badge'

function formatDate(dateString: string) {
  const date = new Date(dateString)
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hours}:${minutes}`
}

function formatFileSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`
}

function formatDuration(seconds?: number) {
  if (!seconds) return '--:--'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

function getVideoStatus(video: Video): { label: string; variant: 'success' | 'warning' | 'secondary' } {
  if (video.duration) {
    return { label: '就绪', variant: 'success' }
  }
  return { label: '处理中', variant: 'warning' }
}

export default function Dashboard() {
  const { data: videosData, isLoading, refetch } = useQuery({
    queryKey: ['videos'],
    queryFn: () => videoAPI.list(),
  })

  const handleDelete = async (e: React.MouseEvent, videoId: number) => {
    e.preventDefault()
    e.stopPropagation()
    if (confirm('确定要删除这个视频吗？')) {
      try {
        await videoAPI.delete(videoId)
        refetch()
      } catch {
        alert('删除失败')
      }
    }
  }

  const videos = videosData?.data.videos || []

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">我的视频</h1>
          <p className="text-muted-foreground mt-1">
            管理和编辑你上传的乒乓球视频
          </p>
        </div>
        <Link to="/upload">
          <Button>
            <Plus className="w-4 h-4 mr-2" />
            上传视频
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <Card>
          <CardContent className="flex items-center justify-center py-12">
            <div className="text-muted-foreground">加载中...</div>
          </CardContent>
        </Card>
      ) : videos.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-muted mb-4">
              <Play className="h-8 w-8 text-muted-foreground" />
            </div>
            <p className="text-lg font-medium mb-2">还没有上传视频</p>
            <p className="text-muted-foreground mb-4">上传你的第一个乒乓球视频，开始智能剪辑</p>
            <Link to="/upload">
              <Button>
                <Plus className="w-4 h-4 mr-2" />
                上传视频
              </Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {videos.map((video: Video) => {
            const status = getVideoStatus(video)
            return (
              <Link key={video.id} to={`/editor/${video.id}`} className="group block">
                <Card className="overflow-hidden hover:shadow-lg transition-all cursor-pointer">
                  {/* Thumbnail */}
                  <div className="aspect-video bg-gradient-to-br from-gray-800 to-gray-600 relative overflow-hidden">
                    <video
                      src={videoAPI.getStreamUrl(video.id)}
                      className="w-full h-full object-cover"
                      muted
                      preload="metadata"
                      playsInline
                    />
                    {/* Play overlay */}
                    <div className="absolute inset-0 flex items-center justify-center bg-black/20 group-hover:bg-black/40 transition-colors">
                      <div className="w-12 h-12 rounded-full bg-white/90 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all scale-90 group-hover:scale-100">
                        <Play className="w-6 h-6 text-primary ml-0.5" />
                      </div>
                    </div>
                    {/* Status badge */}
                    <div className="absolute top-3 left-3">
                      <Badge variant={status.variant}>{status.label}</Badge>
                    </div>
                    {/* Duration */}
                    {video.duration && (
                      <div className="absolute bottom-3 right-3 px-2 py-1 rounded bg-black/70 text-white text-xs font-mono">
                        {formatDuration(video.duration)}
                      </div>
                    )}
                  </div>
                  {/* Info */}
                  <CardContent className="p-4">
                    <h3 className="font-medium text-sm truncate mb-2" title={video.original_name}>
                      {video.original_name}
                    </h3>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3 text-xs text-muted-foreground">
                        <span className="flex items-center gap-1">
                          <HardDrive className="w-3 h-3" />
                          {formatFileSize(video.size)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {formatDate(video.created_at)}
                        </span>
                      </div>
                      <button
                        onClick={(e) => handleDelete(e, video.id)}
                        className="p-1.5 rounded-md hover:bg-destructive/10 text-muted-foreground hover:text-destructive transition-colors"
                        title="删除"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            )
          })}
        </div>
      )}
    </div>
  )
}
