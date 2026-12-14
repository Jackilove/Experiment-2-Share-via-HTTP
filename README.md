# 渡口 · Share via HTTP
Windows 与 iPhone 在同一局域网双向收发。手机使用 Safari，无需安装客户端。电脑端使用 Python 3.14.3 标准库，运行时无需 npm、pip 或外部 CDN。

## 从零开始
1. 获取仓库读权限后执行 git clone https://github.com/Jackilove/Experiment-2-Share-via-HTTP.git ，进入目录。确认 python --version 可用，双击启动.cmd 或运行 python app.py，保留终端。本机管理页自动打开。不要转发终端打印的控制地址。
2. 电脑与 iPhone 接入同一可信 Wi-Fi。电脑点击“开启连接”，用手机相机扫描二维码，在 Safari 打开。默认 IP 按系统路由选择，若 VPN 或虚拟网卡导致错误，按 ipconfig 中 Wi-Fi 的 IPv4 切换后重新扫码。127.0.0.1 只用于单机测试。仅切换地址不会撤销原链接。
3. 电脑拖放或多选文件，手机点下载，在 Safari 的下载列表或“文件”中查看。换一批文件后，手机自动刷新，旧文件直链失效。联系人先导出为 .vcf 再点“联系人”选择。
4. 手机点“选择文件”，从系统菜单选择照片图库或文件。等待发送完成，在电脑“来自 iPhone”点击下载保存。清空收件箱前先保存。手机无法浏览电脑收件箱。每方向各 50 MiB、100 项，电脑发送替换上一批，手机回传累加。
5. 结束连接会清空双向暂存并撤销地址。关网页不会停服务，终端 Ctrl+C 退出。文件在内存中暂存，下载副本不会被撤销。HTTP 无加密，持码者可读发送区和上传，勿分享敏感文件或暴露到公网。
6. 若扫码无法打开，请检查两端网络、无线客户端隔离及 Windows 专用网络对 Python 的访问权限。校园网若禁止设备互访，请换可互访的私人 Wi-Fi。不要关闭整个防火墙。

## 复现与组件
测试另装 Node.js、Edge，运行 npm install --no-save playwright 后 npm test。独立电脑和移动视口通过回环地址自动联测，截图写入 frames。实机验收请按第 2–5 步操作，核对下载内容及结束后的旧链接。详见 TRACE.md。
vendor 内含 [Lucide 0.468.0](https://github.com/lucide-icons/lucide) 与 [QRCode Generator 1.4.4](https://github.com/kazuhikoarase/qrcode-generator)，保留原始许可声明。
