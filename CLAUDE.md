# 剪拼

## 项目描述

这个项目是基于 AI 的自动帮助用户剪辑乒乓球视频的工具，可以自动识别每一回合的乒乓球视频片段，并将它们剪辑成一个完整的视频。用户可以通过这个工具快速生成精彩的乒乓球比赛视频，分享给朋友或者在社交媒体上发布。

## 项目目标

输出 web 端项目，用户可以通过网页上传乒乓球视频，系统自动识别回合并支持剪辑导出。

## 技术栈

- **前端**: React + Vite + TailwindCSS
- **后端**: Python + FastAPI
- **AI**: OpenCV (乒乓球检测与追踪)
- **视频处理**: FFmpeg

## 项目结构

```
web      web 前端 (React + Vite)
server   后端服务 (Python + FastAPI)
docs     文档
```

## 完成事项

- [x] 项目初始化
- [x] 后端基础框架 (FastAPI)
- [x] 前端基础框架 (React + Vite)
- [x] AI 模块 - 乒乓球检测与回合识别
- [x] 视频上传与剪辑功能
- [ ] 测试与优化

## 运行方式

```bash
# 启动后端
cd server && pip install -r requirements.txt && uvicorn app.main:app --reload

# 启动前端
cd web && npm install && npm run dev
```

## 未来计划

- [ ] 集成账号系统，让用户可以保存他们的剪辑历史
- [ ] 开发移动端应用
