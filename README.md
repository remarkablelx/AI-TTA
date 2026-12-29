# AI-TTA

本项目提供乒乓球视频上传、球体跟踪、姿态估计、动作识别和分析报告功能。它与 [remarkablelx/Paddle 的 V4.23 分支](https://github.com/remarkablelx/Paddle/tree/V4.23) 对应同一个项目。Paddle 仓库 fork 自 [UnicFor/PaddlePingPong](https://github.com/UnicFor/PaddlePingPong)。本仓库在根目录维护 Flask 后端，在 `vue/` 维护 Vue 3 + Vite 前端。

仅验证 API 和数据库逻辑时，可直接跳至[轻量测试](#轻量测试)，无需安装 CUDA 或模型依赖。

## 核心框架

[![Flask](https://img.shields.io/badge/Flask-3.1.x-blue)](https://flask.palletsprojects.com/)
[![Vue](https://img.shields.io/badge/Vue-3.x-brightgreen)](https://vuejs.org/)

## 相关技术栈

**后端服务**  
![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.1.x-blue?logo=flask)
![Flask-CORS](https://img.shields.io/badge/Flask--CORS-5.0.x-lightgrey)

**前端服务**  
![Vue3](https://img.shields.io/badge/Vue-3.x-brightgreen?logo=vue.js)
![Pinia](https://img.shields.io/badge/Pinia-2.x-orange?logo=vue.js)
![Vue Router](https://img.shields.io/badge/vue_router-4.x-green?logo=vue.js)
![Vite](https://img.shields.io/badge/Vite-4.x-purple?logo=vite)
![Axios](https://img.shields.io/badge/Axios-1.x-blueviolet)
![piESLint](https://img.shields.io/badge/ESLint-8.x-red?logo=eslint)
![ECharts](https://img.shields.io/badge/ECharts-5.6.x-red?logo=ECharts)

## 项目结构
```
/AI-TTA
├── /aimodel            # AI算法模型
├── /avatar             # 头像图片
├── /config             # 数据库配置
├── /models             # 模型层，存放数据模型类
├── /routes             # 路由层，存放路由处理函数
├── /services           # 服务层，存放业务逻辑处理函数
├── /setup              # 数据库文件和需要修改的库包
├── /vue                # 前端代码
├── app.py              # Flask应用入口
└── requirements.txt    # Python依赖包列表
```

## 🌐 使用方法
### 克隆仓库
```bash
git clone https://github.com/remarkablelx/AI-TTA
cd AI-TTA
```
---
## 后端部署
### 创建虚拟环境
```bash
conda create -n your_env_name python=3.10
conda activate your_env_name
```
### 安装依赖
```bash
pip install -r requirements.txt
```
### 特殊环境安装（一定要再次安装确定环境正确配置）
```bash
# CUDA 11.8 + Torch 2.0.1
pip install torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2 --index-url https://download.pytorch.org/whl/cu118
```
```bash
# NumPy 1.23.5
pip install numpy==1.23.5
```
```bash
# mmcv 2.0.0
pip install mmcv==2.0.0 -f https://download.openmmlab.com/mmcv/dist/cu118/torch2.0/index.html
```
### 还有一个MMAction本身库的一个文件缺失，需要把`setup/drn.rar`
### 解压到`"你的环境\Lib\site-packages\mmaction\models\localizers"`下
![1.png](setup%2F1.png)
![2.png](setup%2F2.png)

### 本地配置

在根目录复制以下模板。已有配置时请保留原文件。

```powershell
Copy-Item .env.example .env
Copy-Item aimodel/report_gen/.env.example aimodel/report_gen/.env
Copy-Item vue/.env.example vue/.env
```

- 根据 `setup/shixun.sql` 初始化独立的 MySQL 数据库。使用专用低权限账户，在根目录 `.env` 设置 `DB_USER`、`DB_PASSWORD`、`DB_HOST`、`DB_PORT`、`DB_NAME`。也可直接设置 `DATABASE_URI`，它优先于分项配置。
- 设置 `QIANFAN_API_KEY` 时优先使用进程环境，其次依次检查 `aimodel/report_gen/.env` 和根目录 `.env`。仅生成报告时需要这个密钥和 OpenAI SDK。生成时会把骨骼关键点发送给千帆服务，使用前请确认数据授权。报告写入 `aimodel/report/`。
- 安装 `python-dotenv` 后程序会读取文件。未安装时请直接设置系统环境变量。禁止提交实际的 `.env` 文件。已公开的凭据需要立即吊销并轮换，删除当前文件无法清除 Git 历史。
- `FLASK_HOST`、`FLASK_PORT`、`FLASK_DEBUG` 默认分别为 `0.0.0.0`、`5000`、`False`。仅本机使用时建议把主机设为 `127.0.0.1`。开发服务器缺少完整的身份鉴权和资源归属检查，请勿直接暴露到公网。
- 前端 `vue/.env` 中的 `VITE_API_BASE_URL` 默认使用 `http://localhost:5000`。修改后重启开发服务器或重新构建。所有 `VITE_` 变量都可能出现在浏览器产物中，禁止放入后端密钥。

### 启动后端

在项目根目录运行 `python app.py`，访问 `http://localhost:5000/` 应返回 `ok`。也可使用 Flask 的 `create_app()` 工厂。真实视频上传需要 OpenCV，完整推理仍需前述模型环境。上传目录为 `aimodel/video/`、`avatar/`，推理产物保存在 `aimodel/video_output/` 和 `aimodel/json/`。为这些目录配置适当的读写权限，保留示例文件。

## 前端部署

使用 Node.js 22.12 或更新的兼容版本，在另一个终端执行以下命令。

```bash
cd vue
npm ci
npm run dev
```

类型检查使用 `npm run type-check`，生产构建使用 `npm run build`，本地预览使用 `npm run preview`。

## 轻量测试

以下 PowerShell 命令在仓库外创建测试环境。测试使用内存 SQLite、临时目录和模拟的推理及报告服务，无需 MySQL、GPU 或外部 API。

```powershell
python -m venv ../ai-tta-test
& ../ai-tta-test/Scripts/python.exe -m pip install Flask Flask-SQLAlchemy Flask-Cors PyMySQL python-dotenv pytest
$env:PYTHONDONTWRITEBYTECODE = "1"
& ../ai-tta-test/Scripts/pytest.exe -p no:cacheprovider -v tests/
```

Linux 或 macOS 激活相应虚拟环境并安装同一组依赖后，可运行 `PYTHONDONTWRITEBYTECODE=1 pytest -p no:cacheprovider -v tests/`。

## 许可证

[MIT](LICENSE) © 2026 remarkablelx。使用第三方模型、数据和组件时请分别遵守其许可条件。
