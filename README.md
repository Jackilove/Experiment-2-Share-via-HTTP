# Share via HTTP · BARA 实验二
在可信局域网中由一台 Windows 电脑提供文件，接收端只需浏览器。Python 3.14.3、Windows、Edge 已测。运行不需要 pip 包。

## 从零复现
1. 在获得仓库读权限后执行 git clone https://github.com/Jackilove/Experiment-2-Share-via-HTTP.git ，进入目录。确认 python --version 可用。双击启动.cmd 或执行 python app.py，保留终端。浏览器自动打开控制页，若被拦截可在本机打开终端打印的管理地址。不要对外发送管理地址。
2. Pick items 选择任意小文件，可按 Ctrl 多选。也可先从通讯录导出虚拟名片，再用“导入联系人”选择 .vcf。一次最多 50 MiB。文件通过 multipart POST 进入内存，服务只按随机批次和序号读取，不开放磁盘目录。
3. 默认生成 127.0.0.1 链接，适合同机测试。跨设备时 Change IP 选择与接收端同网段的 IPv4，再点应用、Share URL、Copy。选择地址只改变链接，服务始终监听全部 IPv4 接口。接收端打开链接并点击文件。复制失败可手动选择地址。无法连接时检查网络隔离和专用网络的防火墙权限。
4. 再选文件会替换旧批次。停止分享后重新打开旧链接应显示 404。刷新或关闭网页不会终止服务，重新打开控制页后可新建批次覆盖旧分享。彻底退出请在终端按 Ctrl+C。已下载副本不能收回。
5. HTTP 无加密、无用户认证，不要在公网使用或分享敏感资料。仅用于小规模演示，没有抗并发滥用设计。

## 实验三复测
另装 Node.js、Edge，在项目内 npm install --no-save playwright 后 node test.cjs。脚本仅监听本机，在两个独立上下文测试，自动退出，frames 下产生 12 张带字幕截图。样本由脚本生成，不需要真实联系人。每张按数字顺序展示 6 秒即为本次 72 秒演示。更多细节见 TRACE.md。
