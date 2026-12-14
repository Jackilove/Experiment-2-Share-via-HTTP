# 2026-12-14 工作记录（北京时间）
## 原始用户 Prompt
- 这是我们现代软件开发实验的实验二任务，这是我们准备做的内容Share_via_HTTP，必须严格按照老师的要求，详细完成任务
- 这是实验报告模板
- 姓名、学号和实际分工  这些先空缺一下，然后仓库我需要你调用github来给我再建一个实验二的仓库

## 输入与取舍
依据 AppForge tasks.json 的 Share_via_HTTP 条目及三页实验课件。选取主功能可演示的范围。模板题头误写实验一，交付稿修为实验二。未上传个人会话、账号凭据或课程原件。
- 1-1 / 1-3：Downloads 长按与 SELECT 对应浏览器文件选择器单选和 Ctrl 多选。测试脚本通过 filechooser 事件注入样本。
- 1-2：Change IP 读取主机解析出的 IPv4 与回环地址，保留端口和批次。自动化仅验证打开、应用回环地址。跨机需另测。
- 2-1：使用 Kkk.vcf 导入，未接入 Android Phone、系统分享面板或原生资源 ID。
- 3-1：Share URL → Copy，验证剪贴板与链接一致。

## 开发顺序与验证
15:21–15:23 读取 PPTX、DOCX 的 XML 和需求文本，确认 50/35/15 分及 6 页限制。未发现本机 Android SDK，选择可独立运行的 Web 应用。
15:23–15:26 Codex 生成 app.py、index.html 和启动脚本。用标准库处理 HTTP、MIME 和随机 URL，控制端仅允许回环来源、匹配 Host 与随机路径，写操作需额外请求头。py_compile 通过。Git 初始化并通过 GitHub API 新建私有库。
15:27–15:28 Python 下载测试依赖等待较久，改用已有 Node Playwright。沙箱中 Edge 启动被拒绝，获准后运行无头 Edge。实测 shipin.mp4 4 B、yinyue.mp3 13 B（传输用字节样本，不可播放）、Kkk.vcf 53 B，三次下载的建议文件名和逐字节断言通过。替换后旧列表 404，停止后列表及直链 404。未测大文件、并发及真实手机。
15:28 起 用 OpenCV 以 1280×720、5 fps 合成截图演示，检查 360 帧。python-docx 套用模板，按会话 token_count 累计差值分段，详见 tokens.csv。模型输入包含工具输出和重复上下文，缓存已计入输入。

