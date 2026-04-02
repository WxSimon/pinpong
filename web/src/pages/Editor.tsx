import { useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import ReactPlayer from 'react-player'
import {
  Play, Scissors, Download, Loader2, Check,
  Sparkles, Clock, ZoomIn, ArrowLeft,
} from 'lucide-react'
import { videoAPI, clipAPI, Segment, AnalyzeResult } from '../services/api'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'
import { Badge } from '../components/ui/badge'
import { cn } from '../lib/utils'

function formatTime(seconds: number) {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}.${Math.floor((seconds % 1) * 10)}`
}

export default function Editor() {
  const { videoId } = useParams<{ videoId: string }>()
  const navigate = useNavigate()
  const playerRef = useRef<ReactPlayer>(null)

  const [playing, setPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [segments, setSegments] = useState<Segment[]>([])
  const [selectedSegments, setSelectedSegments] = useState<Set<number>>(new Set())
  const [analyzing, setAnalyzing] = useState(false)
  const [clipCreating, setClipCreating] = useState(false)
  const [clipId, setClipId] = useState<number | null>(null)

  // Fetch video info
  const { data: videoData, isLoading: videoLoading } = useQuery({
    queryKey: ['video', videoId],
    queryFn: () => videoAPI.get(Number(videoId)),
    enabled: !!videoId,
  })

  const video = videoData?.data

  // Poll clip status
  const { data: clipData } = useQuery({
    queryKey: ['clip', clipId],
    queryFn: () => clipAPI.get(clipId!),
    enabled: !!clipId,
    refetchInterval: (data) => {
      const status = data?.data?.status
      if (status === 'completed' || status === 'failed') {
        return false
      }
      return 2000
    },
  })

  const clipStatus = clipData?.data?.status

  // Analyze video
  const handleAnalyze = async () => {
    if (!videoId) return
    setAnalyzing(true)
    try {
      const result = await videoAPI.analyze(Number(videoId), false)
      const data: AnalyzeResult = result.data
      setSegments(data.segments)
      setSelectedSegments(new Set(data.segments.map((_, i) => i)))
    } catch {
      alert('分析失败，请重试')
    } finally {
      setAnalyzing(false)
    }
  }

  const toggleSegment = (index: number) => {
    const newSelected = new Set(selectedSegments)
    if (newSelected.has(index)) {
      newSelected.delete(index)
    } else {
      newSelected.add(index)
    }
    setSelectedSegments(newSelected)
  }

  const selectAll = () => {
    setSelectedSegments(new Set(segments.map((_, i) => i)))
  }

  const deselectAll = () => {
    setSelectedSegments(new Set())
  }

  const handleCreateClip = async () => {
    if (!videoId || selectedSegments.size === 0) return

    const selectedSegs = segments.filter((_, i) => selectedSegments.has(i))
    setClipCreating(true)

    try {
      const result = await clipAPI.create(Number(videoId), selectedSegs)
      setClipId(result.data.id)
    } catch {
      alert('创建剪辑失败')
      setClipCreating(false)
    }
  }

  const handleDownload = () => {
    if (clipId) {
      window.open(clipAPI.getDownloadUrl(clipId), '_blank')
    }
  }

  const jumpToSegment = (segment: Segment) => {
    if (playerRef.current) {
      playerRef.current.seekTo(segment.start, 'seconds')
      setCurrentTime(segment.start)
    }
  }

  const totalSelectedDuration = segments
    .filter((_, i) => selectedSegments.has(i))
    .reduce((acc, seg) => acc + (seg.end - seg.start), 0)

  if (videoLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={() => navigate('/')}>
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <div>
            <h1 className="text-xl font-bold">{video?.original_name}</h1>
            <div className="flex items-center gap-3 text-sm text-muted-foreground mt-0.5">
              <span>{formatTime(video?.duration || 0)}</span>
              <span>{video?.width}x{video?.height}</span>
            </div>
          </div>
        </div>
        <Button variant="outline" size="icon" onClick={() => playerRef.current?.getInternalPlayer()?.requestFullscreen?.()}>
          <ZoomIn className="w-4 h-4" />
        </Button>
      </div>

      {/* Main content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Video Player + Timeline */}
        <div className="lg:col-span-2 space-y-4">
          {/* Video Player */}
          <div className="aspect-video bg-black rounded-xl overflow-hidden shadow-lg">
            {video && (
              <ReactPlayer
                ref={playerRef}
                url={videoAPI.getStreamUrl(video.id)}
                width="100%"
                height="100%"
                playing={playing}
                onProgress={({ playedSeconds }) => setCurrentTime(playedSeconds)}
                controls
              />
            )}
          </div>

          {/* Current time */}
          <div className="text-sm font-mono text-muted-foreground text-center">
            {formatTime(currentTime)} / {formatTime(video?.duration || 0)}
          </div>

          {/* Analyze button - show when no segments */}
          {segments.length === 0 && (
            <Card>
              <CardContent className="py-8 flex flex-col items-center gap-4">
                <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center">
                  <Sparkles className="w-8 h-8 text-primary" />
                </div>
                <div className="text-center">
                  <p className="font-medium mb-1">AI 自动识别回合</p>
                  <p className="text-sm text-muted-foreground">
                    点击按钮，AI 将自动分析视频中的乒乓球回合
                  </p>
                </div>
                <Button
                  onClick={handleAnalyze}
                  disabled={analyzing}
                  size="lg"
                  className="gap-2"
                >
                  {analyzing ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      正在分析视频...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-5 h-5" />
                      开始 AI 分析
                    </>
                  )}
                </Button>
              </CardContent>
            </Card>
          )}

          {/* Timeline + Segment List */}
          {segments.length > 0 && (
            <Card>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <CardTitle className="text-base flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-primary" />
                  识别到 {segments.length} 个回合
                </CardTitle>
                <div className="flex gap-2">
                  <Button variant="ghost" size="sm" onClick={selectAll}>全选</Button>
                  <Button variant="ghost" size="sm" onClick={deselectAll}>取消全选</Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {/* Timeline bar */}
                <div className="relative h-10 bg-muted rounded-lg overflow-hidden">
                  {/* Playhead */}
                  <div
                    className="absolute top-0 h-full w-0.5 bg-red-500 z-10 transition-all"
                    style={{ left: `${(currentTime / (video?.duration || 1)) * 100}%` }}
                  />
                  {segments.map((seg, i) => {
                    const startPercent = (seg.start / (video?.duration || 1)) * 100
                    const widthPercent = ((seg.end - seg.start) / (video?.duration || 1)) * 100
                    const isSelected = selectedSegments.has(i)

                    return (
                      <div
                        key={i}
                        className={cn(
                          "absolute h-full cursor-pointer transition-all rounded-sm flex items-center justify-center text-[10px] font-bold",
                          isSelected
                            ? "bg-primary text-primary-foreground"
                            : "bg-primary/20 text-primary/50 hover:bg-primary/30"
                        )}
                        style={{
                          left: `${startPercent}%`,
                          width: `${Math.max(widthPercent, 1)}%`,
                        }}
                        onClick={() => toggleSegment(i)}
                        title={`回合 ${i + 1}: ${formatTime(seg.start)} - ${formatTime(seg.end)}`}
                      >
                        {widthPercent > 3 && (i + 1)}
                      </div>
                    )
                  })}
                </div>

                {/* Segment list */}
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {segments.map((seg, i) => {
                    const isSelected = selectedSegments.has(i)
                    const duration = seg.end - seg.start

                    return (
                      <div
                        key={i}
                        className={cn(
                          "flex items-center justify-between p-3 rounded-lg cursor-pointer transition-all border-2",
                          isSelected
                            ? "bg-primary/5 border-primary"
                            : "border-transparent hover:bg-muted/50"
                        )}
                        onClick={() => toggleSegment(i)}
                      >
                        <div className="flex items-center gap-3">
                          {/* Checkbox */}
                          <div className={cn(
                            "w-5 h-5 rounded flex items-center justify-center transition-colors",
                            isSelected
                              ? "bg-primary text-primary-foreground"
                              : "border border-input"
                          )}>
                            {isSelected && <Check className="w-3 h-3" />}
                          </div>
                          <span className="font-medium text-sm">回合 {i + 1}</span>
                          <Badge variant="outline" className="font-mono text-xs">
                            {duration.toFixed(1)}s
                          </Badge>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-muted-foreground font-mono">
                            {formatTime(seg.start)} - {formatTime(seg.end)}
                          </span>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7"
                            onClick={(e) => {
                              e.stopPropagation()
                              jumpToSegment(seg)
                            }}
                          >
                            <Play className="w-3.5 h-3.5" />
                          </Button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        {/* Right: Sidebar */}
        <div className="space-y-4">
          {/* Video info */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">视频信息</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">时长</span>
                <span className="font-mono">{formatTime(video?.duration || 0)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">分辨率</span>
                <span className="font-mono">{video?.width}x{video?.height}</span>
              </div>
            </CardContent>
          </Card>

          {/* Selection summary & actions */}
          {segments.length > 0 && (
            <>
              {/* Stats */}
              <Card>
                <CardContent className="pt-6">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="text-center">
                      <p className="text-2xl font-bold">{selectedSegments.size}</p>
                      <p className="text-xs text-muted-foreground">已选回合</p>
                    </div>
                    <div className="text-center">
                      <p className="text-2xl font-bold">
                        {totalSelectedDuration.toFixed(1)}s
                      </p>
                      <p className="text-xs text-muted-foreground">总时长</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Create clip button */}
              {selectedSegments.size > 0 && (
                <div className="space-y-3">
                  <Button
                    onClick={handleCreateClip}
                    disabled={clipCreating || clipStatus === 'processing'}
                    className="w-full"
                    size="lg"
                  >
                    {clipCreating || clipStatus === 'processing' ? (
                      <>
                        <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                        正在生成剪辑...
                      </>
                    ) : (
                      <>
                        <Scissors className="w-5 h-5 mr-2" />
                        生成剪辑 ({selectedSegments.size} 个回合)
                      </>
                    )}
                  </Button>

                  {clipStatus === 'completed' && (
                    <Button
                      onClick={handleDownload}
                      className="w-full"
                      size="lg"
                      variant="outline"
                    >
                      <Download className="w-5 h-5 mr-2" />
                      下载剪辑
                    </Button>
                  )}

                  {clipStatus === 'failed' && (
                    <div className="p-3 bg-destructive/10 text-destructive rounded-lg text-sm text-center">
                      剪辑生成失败，请重试
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
