import { useState, useRef } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Bug, Upload, Loader2, CheckCircle, XCircle, Trash2 } from 'lucide-react'
import { debugAPI, DetectionResult } from '../services/api'
import { Button } from '../components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card'

export default function Debug() {
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dragActive, setDragActive] = useState(false)
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [confidence, setConfidence] = useState(0.3)
  const [results, setResults] = useState<DetectionResult[]>([])

  const detectMutation = useMutation({
    mutationFn: () => debugAPI.detectImages(selectedFiles, confidence),
    onSuccess: (response) => {
      setResults(response.data.results)
    },
  })

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragActive(false)
    const files = Array.from(e.dataTransfer.files).filter(isImageFile)
    setSelectedFiles((prev) => [...prev, ...files])
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files).filter(isImageFile)
      setSelectedFiles((prev) => [...prev, ...files])
    }
  }

  const isImageFile = (file: File) => {
    const ext = file.name.split('.').pop()?.toLowerCase()
    return ['jpg', 'jpeg', 'png', 'webp', 'bmp'].includes(ext || '')
  }

  const removeFile = (index: number) => {
    setSelectedFiles((prev) => prev.filter((_, i) => i !== index))
  }

  const clearAll = () => {
    setSelectedFiles([])
    setResults([])
  }

  const handleDetect = () => {
    if (selectedFiles.length > 0) {
      detectMutation.mutate()
    }
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-orange-500">
          <Bug className="h-5 w-5 text-white" />
        </div>
        <div>
          <h1 className="text-2xl font-bold">模型调试</h1>
          <p className="text-sm text-muted-foreground">
            批量上传图片测试模型检测效果
          </p>
        </div>
      </div>

      {/* Config Card */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">检测配置</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-4">
            <label className="text-sm font-medium">置信度阈值:</label>
            <input
              type="range"
              min="0.1"
              max="0.9"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(parseFloat(e.target.value))}
              className="w-48"
            />
            <span className="text-sm font-mono bg-muted px-2 py-1 rounded">
              {confidence.toFixed(2)}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Upload Area */}
      <Card className="border-2 border-dashed hover:border-primary/50 transition-colors">
        <CardContent className="pt-6">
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
              accept="image/*"
              multiple
              onChange={handleFileSelect}
              className="hidden"
            />
            <Upload className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
            <p className="text-lg font-medium">拖拽图片到此处或点击选择</p>
            <p className="text-sm text-muted-foreground mt-1">
              支持 JPG, PNG, WEBP, BMP 格式
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Selected Files */}
      {selectedFiles.length > 0 && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">
              已选择 {selectedFiles.length} 张图片
            </CardTitle>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={clearAll}
              >
                <Trash2 className="w-4 h-4 mr-2" />
                清空
              </Button>
              <Button
                size="sm"
                onClick={handleDetect}
                disabled={detectMutation.isPending}
              >
                {detectMutation.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    检测中...
                  </>
                ) : (
                  '开始检测'
                )}
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {selectedFiles.map((file, index) => (
                <div
                  key={index}
                  className="flex items-center gap-2 bg-muted px-3 py-1.5 rounded-lg text-sm"
                >
                  <span className="max-w-[150px] truncate">{file.name}</span>
                  <button
                    onClick={(e) => {
                      e.stopPropagation()
                      removeFile(index)
                    }}
                    className="text-muted-foreground hover:text-destructive"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Error */}
      {detectMutation.isError && (
        <div className="p-4 bg-destructive/10 border border-destructive/20 text-destructive rounded-xl text-sm">
          检测失败: {detectMutation.error?.response?.data?.detail || detectMutation.error?.message}
        </div>
      )}

      {/* Results */}
      {results.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-semibold">检测结果</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {results.map((result, index) => (
              <Card key={index} className="overflow-hidden">
                {result.annotated_image ? (
                  <img
                    src={`data:image/jpeg;base64,${result.annotated_image}`}
                    alt={result.filename}
                    className="w-full aspect-video object-cover"
                  />
                ) : (
                  <div className="w-full aspect-video bg-muted flex items-center justify-center">
                    <span className="text-muted-foreground">无图片</span>
                  </div>
                )}
                <CardContent className="p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-sm truncate max-w-[180px]">
                      {result.filename}
                    </span>
                    {result.error ? (
                      <XCircle className="w-5 h-5 text-destructive" />
                    ) : (
                      <CheckCircle className="w-5 h-5 text-green-500" />
                    )}
                  </div>
                  {result.error ? (
                    <p className="text-xs text-destructive">{result.error}</p>
                  ) : (
                    <div className="space-y-1">
                      <p className="text-sm text-muted-foreground">
                        检测到 <span className="font-medium text-foreground">{result.detections.length}</span> 个球
                      </p>
                      {result.detections.length > 0 && (
                        <div className="text-xs text-muted-foreground space-y-0.5">
                          {result.detections.slice(0, 3).map((det, i) => (
                            <div key={i} className="flex justify-between">
                              <span>球 {i + 1}</span>
                              <span className="font-mono">
                                ({det.x.toFixed(0)}, {det.y.toFixed(0)}) - {det.confidence.toFixed(2)}
                              </span>
                            </div>
                          ))}
                          {result.detections.length > 3 && (
                            <p className="text-xs">... 还有 {result.detections.length - 3} 个</p>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
