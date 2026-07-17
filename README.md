# 衡鉴门禁

完全本地运行的单门人脸门禁 MVP。当前版本提供管理员登录、人员管理、通行事件、角色保护的安全设置、远程开门审计、模拟门锁控制器、加密媒体存储基础设施，以及本地 OpenCV/ONNX 模型适配入口。

## 本机启动

```powershell
cd backend
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

另开终端运行 `cd frontend; npm install; npm run dev`，访问 `http://localhost:5173`。开发初始账号为 `admin`，密码为 `ChangeMe123!`，部署前必须替换。

## Docker

按 `.env.example` 设置随机会话密钥、PostgreSQL 密码、首次管理员密码和 32 字节 URL-safe Base64 数据密钥，运行 `docker compose up --build`，访问 `http://localhost:8080`。缺少任一生产密钥时 Compose 或 API 会拒绝启动。

登录页办公空间照片来自 Unsplash，已作为本地静态文件打包，运行时不访问外网。

## 离线模型

模型不会运行时下载或提交仓库。复制 `models/manifest.example.json`，填写经过安全和许可证审查的模型文件、SHA-256 与许可证，然后运行 `python scripts/import_models.py <离线模型目录> <清单文件>`。缺少活体模型时生产识别链路必须拒绝，不能静默跳过。
