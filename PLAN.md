# 剪拼 - 项目开发计划

## 总体进度

### Phase 1: 基础架构 ✅
- [x] 项目重构 - 统一使用 Python (FastAPI)
- [x] 后端基础框架 (FastAPI + JWT认证)
- [x] 前端基础框架 (React + Vite + TailwindCSS)
- [x] 视频上传功能
- [x] AI 模块 - 乒乓球检测与回合识别
- [x] 视频剪辑功能 (FFmpeg)
- [x] 前端编辑器页面

### Phase 1.5: AI 模块升级 ✅
- [x] 检测器插件化架构 (策略模式)
- [x] YOLOv8 深度学习检测器 (默认)
- [x] OpenCV 颜色检测器 (保留为备选)
- [x] 检测器批量推理支持

### Phase 2: 前端 UI 升级 🔄
- [ ] 集成 shadcn/ui 组件库
- [ ] 重构页面布局（C段产品设计）
- [ ] 优化操作流程（简洁高效）
- [ ] 统一视觉风格（主流审美）

### Phase 2: 前端 UI 升级 🔄
- [x] 集成 shadcn/ui 组件库
- [ ] 重构页面布局（C段产品设计)
- [ ] 优化操作流程（简洁高效)
- [ ] 统一视觉风格（主流审美 - 巻加渐变背景和 瀑览效果

---

## 技术架构

```
┌─────────────────────────────────────────────────┐
│                 Web 前端                      │
│         React + Vite + TailwindCSS             │
└─────────────────────┬───────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│              Python 后端 (FastAPI)              │
│  ┌───────────┬───────────┬────────────────┐   │
│  │  用户认证  │  视频管理  │  剪辑处理   │   │
│  └───────────┴───────────┴────────────────┘   │
│  ┌───────────────────────────────────────────┐   │
│  │       AI 模块 (插件化检测器)              │   │
│  │  ┌─────────────┐  ┌──────────────────┐   │   │
│  │  │  YOLOv8 ⭐  │  │  OpenCV 颜色     │   │   │
│  │  │  (默认)     │  │  (备选)          │   │   │
│  │  └─────────────┘  └──────────────────┘   │   │
│  │  ┌─────────────────────────────────────┐   │   │
│  │  │  回合识别 (运动轨迹分析)            │   │   │
│  │  └─────────────────────────────────────┘   │   │
│  └───────────────────────────────────────────┘   │
│  ┌───────────────────────────────────────────┐   │
│  │       视频处理 (FFmpeg)                   │   │
│  │   - 视频片段提取                          │   │
│  │   - 视频片段合并                          │   │
│  └───────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│                  文件存储                       │
│     uploads/ (原始视频)  outputs/ (剪辑结果)   │
└─────────────────────────────────────────────────┘
```

## 项目结构

```
pinpong/
├── web/                    # React 前端
│   ├── src/
│   │   ├── components/
│   │   │   └── Layout.tsx
│   │   ├── pages/
│   │   │   ├── Login.tsx
│   │   │   ├── Register.tsx
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Upload.tsx
│   │   │   └── Editor.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── store/
│   │   │   └── authStore.ts
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── server/                 # Python 后端
│   ├── app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── videos.py
│   │   │   └── clips.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── models.py
│   │   │   ├── auth.py
│   │   │   ├── ai.py            # 回合分析主入口
│   │   │   ├── video.py
│   │   │   └── detectors/       # 检测器插件模块
│   │   │       ├── __init__.py  # 检测器注册表
│   │   │       ├── base.py      # 检测器基类
│   │   │       ├── yolo_detector.py    # YOLOv8 检测器
│   │   │       └── color_detector.py   # OpenCV 颜色检测器
│   │   └── main.py
│   ├── uploads/
│   ├── outputs/
│   └── requirements.txt
│
├── docs/
└── README.md
```

## 检测器插件架构

检测器采用策略模式设计，所有检测器继承 `BallDetectorBase` 基类，实现统一的 `detect` 和 `detect_batch` 接口。

### 已支持的检测器

| 检测器 | 标识 | 说明 |
|--------|------|------|
| YOLOv8 | `yolo` | 基于 ultralytics 的深度学习检测，默认使用 yolov8n + sports ball |
| OpenCV 颜色 | `color` | 基于 HSV 颜色空间 + 轮廓检测，轻量方案 |

### 切换检测器

```python
from app.core.detectors import get_detector

# 使用 YOLOv8 (默认)
detector = get_detector("yolo", model_size="n", confidence=0.3)

# 使用 OpenCV 颜色检测
detector = get_detector("color")

# 使用自定义训练的 YOLO 模型
detector = get_detector("yolo", model_path="path/to/custom_model.pt")
```

### 添加新检测器

1. 在 `server/app/core/detectors/` 下创建新文件
2. 继承 `BallDetectorBase` 并实现 `detect`、`detect_batch`、`name` 方法
3. 在 `__init__.py` 的 `DETECTORS` 字典中注册

## 快速开始

### 1. 安装后端依赖
```bash
cd server
pip install -r requirements.txt
```

> 注意: YOLOv8 会自动安装 PyTorch，首次下载模型约需 6MB (yolov8n)

### 2. 启动后端服务
```bash
cd server
uvicorn app.main:app --reload --port 8000
```

### 3. 安装前端依赖
```bash
cd web
npm install
```

### 4. 启动前端开发服务器
```bash
cd web
npm run dev
```

### 5. 访问应用
打开浏览器访问 http://localhost:5173

1. 注册账号
2. 上传乒乓球视频
3. 点击"AI 自动识别回合"
4. 选择想要的回合
5. 点击"生成剪辑"
6. 下载剪辑结果

## API 接口

### 认证
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/auth/me` - 获取当前用户

### 视频
- `POST /api/videos/upload` - 上传视频
- `GET /api/videos` - 获取视频列表
- `GET /api/videos/{id}` - 获取视频详情
- `DELETE /api/videos/{id}` - 删除视频
- `POST /api/videos/{id}/analyze` - AI 分析视频
- `GET /api/videos/{id}/stream` - 流式播放视频

### 剪辑
- `POST /api/clips/create` - 创建剪辑任务
- `GET /api/clips/{id}` - 获取剪辑状态
- `GET /api/clips/{id}/download` - 下载剪辑结果

## 注意事项

1. 确保 FFmpeg 已安装: `brew install ffmpeg` (macOS)
2. 当前使用内存存储，生产环境请使用数据库
3. 默认用户密码需要至少 6 位
4. YOLOv8 首次运行会自动下载模型文件 (~6MB)

---

## 最后更新
2026-03-30
