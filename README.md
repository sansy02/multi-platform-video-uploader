# 多平台视频一键发布工具：抖音、小红书、视频号、B站、TikTok、YouTube 自动上传

![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**剪好一个视频，只填一次标题、封面、标签，就能自动发到抖音、小红书、视频号、B站、TikTok、YouTube。**
双击运行，中文菜单一步一步问你，不用写代码、不用记命令。

> One-click video uploader for Douyin, Xiaohongshu (RedNote), WeChat Channels, Bilibili, TikTok and YouTube — double-click, Chinese menu, no coding. [English summary](#english)

关键词：一键发布、多平台同步发布、视频自动上传、批量发视频、短视频矩阵、自媒体工具、抖音自动发布、小红书自动发布、视频号自动发布、B站自动投稿、TikTok 自动上传、YouTube 自动上传

---

## 能做什么

- **一次填写，多平台发布**：一个视频同时发到 6 个平台，也可以只选其中几个。
- **定时发布**：输入 `2026-12-05 20:00` 这样的时间就行（YouTube 除外，会先传成私享）。
- **自动设置封面**：给一张竖版或横版封面，助手按平台自动分配；缺哪种会再问你。
- **自动检查登录**：发之前先检查各平台登录，过期了当场扫码重新登录。
- **全中文、零代码**：每一步都有中文提示，把视频、封面直接拖进窗口就行。
- **贴心提醒**：标题、话题超出平台限制会提前提醒；视频号可以只存草稿；YouTube 可选公开 / 不公开列出 / 私享。

适合：自媒体博主、短视频创作者、小商家、做矩阵号的团队——同一条视频要发好几个平台，又不想一个个网页手动传的人。

## 支持的平台

| 平台 | 怎么登录 | 定时发布 | 封面 | 备注 |
| --- | --- | --- | --- | --- |
| 抖音 | 抖音 App 扫码 | ✅ | ✅ 竖版 / 横版 | 偶尔要输短信验证码 |
| 小红书 | 小红书 App 扫一扫 | ✅ 14 天内 | ✅ | 标题最多 20 字，话题最多 10 个 |
| 视频号 | 微信扫码 | ✅ | ✅ 竖版 / 横版 | 可以只存草稿；登录过期比较快 |
| B站 | B站 App 扫码 | ✅ | ✅ 横版 | 至少 1 个标签，要选分区 |
| TikTok | 网页登录 | ✅ 10 天内 | ✅ | 电脑要能打开 tiktok.com |
| YouTube | Google 账号登录 | ❌ 先传成私享 | ✅ | 电脑要装 Google Chrome；自定义封面要先验证手机号 |

## 下载和安装（Windows，只需要做一次）

1. **下载**：点本页上方绿色的 **Code** 按钮 → **Download ZIP**。
   解压前先右键 ZIP →「属性」→ 勾选「解除锁定」→「确定」，再解压到任意文件夹（比如桌面）。
   会用 git 的也可以：`git clone https://github.com/sansy02/multi-platform-video-uploader.git`
2. **安装**：打开解压出来的文件夹，双击 **`安装.bat`**。
   它会自动装好 Python 3.11、所需依赖和浏览器内核，大约 5~10 分钟（看网速），看到「安装完成」就好了。
   - 如果弹出「Windows 已保护你的电脑」：点「更多信息」→「仍要运行」。
3. 要发 YouTube 的话，电脑上需要装有 [Google Chrome](https://www.google.com/chrome/)。

> 系统要求：Windows 10 / 11。发视频助手和安装脚本只为 Windows 准备；macOS / Linux 可以用原项目的 `sau` 命令行，见 [原项目说明](./README_upstream.md) 和 [安装说明](./docs/install.md)。

## 怎么用

**1. 打开助手**：双击 **`发视频.bat`**，出现菜单：

```
  1  发视频
  2  检查登录状态
  3  登录 / 重新登录某个平台
  0  退出
```

**2. 第一次用先登录**：选 `3`，把要发的平台逐个登录一遍（大多是用手机 App 扫码）。
登录信息保存在本地的 `cookies` 文件夹里，下次不用再登。

**3. 发视频**：选 `1`，跟着提示填就行。下面是一次真实的问答过程（`D:\视频\…` 这些是你自己的文件）：

```
【1】视频文件
  把视频文件拖进这个窗口，再按回车（也可以粘贴完整路径）：D:\视频\周末vlog.mp4

【2】发到哪些平台？   1 抖音   2 视频号   3 B站   4 TikTok   5 YouTube   6 小红书
  输入数字，可以多选（例如 16 = 抖音+小红书，123456 = 全部）：16

  先检查这几个平台的登录（同时检查，大约半分钟）……

【3】封面
  把封面图片拖进这个窗口，再按回车（JPG 或 PNG）；不要封面就直接回车：D:\视频\封面.png
  这是一张竖版封面（1080×1440）。

【4】标题
  标题：周末去海边，太治愈了

【5】简介：可以写多行，每行写完按回车；全部写完后，在空行上再按一次回车。中间不要留空行。
  不需要简介就直接按回车。

【6】标签：用空格或逗号隔开，不用写 #。不要标签就直接按回车。
  标签：旅行 vlog 海边

【7】什么时候发？
  直接回车 = 马上发布
  定时发布就输入时间，例如 2026-12-05 20:00（建议在 2 小时以后、10 天以内）
  发布时间：2026-12-06 20:00
```

核对一遍信息，输入 `y` 回车，它就会在后台一个平台一个平台地发，最后显示结果：`√` 成功，`×` 失败。

📖 **详细教程**（每一步怎么填、各平台怎么登录、出错了怎么办）：[上传说明.md](./上传说明.md)

## 常见问题

**安全吗？我的账号会被上传到哪里？**
全部在你自己的电脑上运行，登录信息只保存在本地的 `cookies` 文件夹，不会上传到任何服务器。**不要把 `cookies` 文件夹发给任何人。**

**要钱吗？**
免费、开源（MIT 许可证）。

**会不会被封号？**
程序模拟的是正常的网页操作，但自动化发布仍可能不符合某些平台的规则。请正常发布自己的内容，不要刷量，风险自负。

**以前能用，突然不行了？**
平台网页经常改版，自动化脚本可能跟着失效。先看[上传说明.md](./上传说明.md)的「遇到问题」，解决不了欢迎提 [Issue](https://github.com/sansy02/multi-platform-video-uploader/issues)。

**发抖音为什么带了「内容由AI生成」的声明？**
这是上传代码的默认设置。视频不是 AI 做的话，发完去抖音创作者中心 → 作品管理 →「编辑作品」→「自主声明」里改掉（每个作品最多改 5 次）。

**苹果电脑能用吗？**
发视频助手和安装脚本目前只支持 Windows。macOS 可以用原项目的 `sau` 命令行（见 [原项目说明](./README_upstream.md)）。

## 和原项目相比改了什么

本项目基于 [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) 的 v1.0.0-skills.2 版本修改，主要改动：

- **新增「发视频助手」**（`发视频.bat` + `easy_upload.py`）：全中文菜单，一次填写发多个平台；自动检查和重新登录；横竖封面自动分配；标题、话题超长提醒。
- **新增一键安装**（`安装.bat` + `install.ps1`）和中文新手教程（`上传说明.md`）。
- **TikTok**：适配 2026 年 12 月新版 TikTok Studio（新的「自动内容检查」弹窗、新的封面编辑器和定时选择器），修好上传失败。
- **小红书**：适配新版封面编辑器；视频真正传完才发布；不再把每条视频都误标成「来源转载」；发布超时不再无限重试。
- **抖音**：修好大视频一直上传失败（去掉会拦截上传请求的注入脚本）；连续失败 5 次自动停止；页面加载慢不再白白超时。
- **YouTube**：修好原版每次上传都报错（调用了不存在的定时函数）；后台运行时不再被 YouTube Studio 判成「不支持的浏览器」；不支持的定时改为明确提示。
- 补上 TikTok 需要的 `playwright` 依赖。

## 致谢与许可

- 原项目：[dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload)（MIT License）。感谢原作者和所有贡献者！原项目的说明文档保留在 [README_upstream.md](./README_upstream.md)。
- 本项目同样以 [MIT License](./LICENSE) 发布。
- 免责声明：本工具仅供学习和提高个人发布效率使用。请遵守各平台的用户协议和社区规范，因使用本工具产生的一切后果由使用者自行承担。

觉得好用的话，点右上角 ⭐ **Star** 支持一下，也能让更多需要的人搜到它。

---

## English

**Multi-platform video uploader** — post one video to Douyin, Xiaohongshu (RedNote), WeChat Channels (Shipinhao), Bilibili, TikTok and YouTube in one go, with scheduling and covers.

- Windows 10/11. Download the ZIP (or `git clone`), double-click `安装.bat` (install) once, then double-click `发视频.bat` (upload helper) and follow the Chinese prompts.
- Logins are QR-code / browser based and stay on your own computer (`cookies` folder).
- Based on [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) (MIT), with fixes for the December 2026 TikTok Studio and Xiaohongshu page changes, Douyin/YouTube upload fixes, a one-click installer and a Chinese step-by-step helper. The original README is kept as [README_upstream.md](./README_upstream.md).
