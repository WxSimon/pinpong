# 剪拼 - PingPong Clip

基于 AI 的乒乓球视频自动剪辑工具。

## 功能特性

- 自动识别乒乓球视频中的回合片段
- 支持自定义剪辑，生成精彩集锦
- 支持 Web 端访问

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **前端** | React 18 + Vite | 现代化前端框架 |
| **样式** | TailwindCSS | 实用优先的 CSS 框架 |
| **后端** | Python + FastAPI | 高性能异步 API 框架 |
| **AI** | OpenCV | 视频分析与球检测 |
| **视频处理** | FFmpeg | 视频剪辑与合并 |

## 项目结构

```
pinpong/
├── web/                    # React 前端
│   ├── src/
│   │   ├── components/   # 通用组件
│   │   ├── pages/        # 页面组件
│   │   ├── services/     # API 服务
│   │   └── store/        # 状态管理
│   └── package.json
│
├── server/                 # Python 后端
│   ├── app/
│   │   ├── api/           # API 路由
│   │   ├── core/          # 核心模块 (AI, 视频, 认证)
│   │   └── main.py        # 入口文件
│   ├── uploads/           # 上传的视频文件
│   ├── outputs/           # 生成的剪辑文件
│   └── requirements.txt
│
└── docs/                   # 文档
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- FFmpeg

### 安装 FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu:**
```bash
sudo apt install ffmpeg
```

### 启动后端

```bash
cd server

# 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --reload --port 8000
```

### 启动前端

```bash
cd web

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 访问应用

打开浏览器访问: http://localhost:5173

## 使用流程

1. **注册/登录** - 创建账号或登录
2. **上传视频** - 上传乒乓球比赛视频
3. **AI 分析** - 点击"AI 自动识别回合"按钮
4. **选择片段** - 选择想要保留的回合
5. **生成剪辑** - 点击"生成剪辑"按钮
6. **下载视频** - 下载生成的精彩集锦

## API 文档

后端服务启动后，访问 http://localhost:8000/docs 查看 Swagger API 文档。

## License

MIT
