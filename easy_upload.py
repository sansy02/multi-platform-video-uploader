"""发视频助手：双击项目文件夹里的「发视频.bat」打开，按中文提示一步步填就行。

  1 发视频        选视频、选平台（会先检查登录，过期的当场重新登录）、选封面、填标题/简介/标签、
                  选时间，核对后一个平台一个平台地发
  2 检查登录状态  看抖音 / 视频号 / B站 / TikTok / YouTube / 小红书 哪个登录过期了
  3 重新登录      按提示扫码或登录

它只是替你拼好并运行「上传说明.md」里的那些命令（sau ... 和 tiktok_upload.py），账号统一用 creator。
测试用：.venv\Scripts\python.exe easy_upload.py --dry-run   只显示要运行的命令，不会真的发布或登录。
"""
from __future__ import annotations

import ctypes
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAU = str(ROOT / ".venv" / "Scripts" / "sau.exe")
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
ACCOUNT = "creator"
DRY_RUN = "--dry-run" in sys.argv
LINE = "=" * 60
STOPPED = "stopped"
CTRL_C_EXIT_CODES = {3221225786, -1073741510}  # Windows 上程序被 Ctrl+C 结束时的退出码

PLATFORMS = {"1": "抖音", "2": "视频号", "3": "B站", "4": "TikTok", "5": "YouTube", "6": "小红书"}
PLATFORM_MENU = "1 抖音   2 视频号   3 B站   4 TikTok   5 YouTube   6 小红书"
SAU_NAMES = {"抖音": "douyin", "视频号": "tencent", "B站": "bilibili", "YouTube": "youtube", "小红书": "xiaohongshu"}
XHS_MAX_TAGS = 10  # 小红书最多 10 个话题，超过 sau 会直接报错
BILI_TIDS = ("21 日常 · 138 搞笑 · 76 美食制作 · 17 单机游戏 · 172 手机游戏\n"
             "  201 科学科普 · 95 数码 · 164 健身 · 183 影视剪辑 · 130 音乐综合")
YT_VISIBILITY = {"": "public", "1": "public", "2": "unlisted", "3": "private"}
YT_VISIBILITY_NAMES = {"public": "公开", "unlisted": "不公开列出（有链接的人才能看）", "private": "私享（只有自己能看）"}
COVER_EXTS = {".jpg", ".jpeg", ".png"}
PORTRAIT_PLATFORMS = ("抖音", "视频号", "TikTok", "小红书")  # 用竖版封面（3:4 / 9:16）
LANDSCAPE_PLATFORMS = ("B站", "YouTube")           # 用横版封面（16:9）

CHECKS = {
    "抖音": [SAU, "douyin", "check", "--account", ACCOUNT],
    "视频号": [SAU, "tencent", "check", "--account", ACCOUNT],
    "B站": [SAU, "bilibili", "check", "--account", ACCOUNT],
    "TikTok": [PY, "tiktok_upload.py", "--check"],
    "YouTube": [SAU, "youtube", "check", "--account", ACCOUNT],
    "小红书": [SAU, "xiaohongshu", "check", "--account", ACCOUNT],
}

LOGINS = {
    "抖音": ([SAU, "douyin", "login", "--account", ACCOUNT, "--headed"],
             "会弹出浏览器窗口：2 分钟内用抖音 App 扫码，并在手机上确认。\n"
             "  如果网页要短信验证码，就在那个浏览器窗口里填。"),
    "视频号": ([SAU, "tencent", "login", "--account", ACCOUNT, "--headed"],
               "会弹出浏览器窗口：尽快用微信扫码，并在手机上确认。"),
    "B站": ([SAU, "bilibili", "login", "--account", ACCOUNT],
            "下面会出现一个选择菜单：用键盘 ↑↓ 方向键选到「扫码登录」，按回车，\n"
            "  然后用 B站 App 扫窗口里的二维码。二维码显示不全的话，打开项目文件夹里的 qrcode.png 扫。"),
    "TikTok": ([PY, "tiktok_login.py"],
               "会弹出浏览器窗口：在里面登录 TikTok（用什么方式登录都行）。\n"
               "  登录好、看到自己的账号后，点「Playwright Inspector」窗口左上角的 Resume ▶ 才会保存。\n"
               "  找不到这个窗口的话，看看任务栏。"),
    "YouTube": ([SAU, "youtube", "login", "--account", ACCOUNT],
                "会弹出 Chrome 浏览器窗口：在里面登录你的 Google 账号（密码、两步验证都在那个窗口里完成）。\n"
                "  进到 YouTube Studio 就会自动保存，最多等 10 分钟。如果提示创建频道，先把频道创建好。"),
    "小红书": ([SAU, "xiaohongshu", "login", "--account", ACCOUNT, "--headed"],
              "会弹出浏览器窗口：5 分钟内用小红书 App 的「扫一扫」扫码，并在手机上确认。\n"
              "  窗口里的二维码显示不全的话，打开项目文件夹 cookies 里最新的 xhs_login_qrcode 图片扫。"),
}


# ---------- 问答 ----------

def ask(prompt: str) -> str:
    return input(prompt).strip().lstrip("﻿")


def ask_required(prompt: str) -> str:
    while True:
        value = ask(prompt)
        if value:
            return value
        print("  这一项必须填。")


def ask_file(prompt: str) -> str:
    while True:
        raw = ask(prompt).strip("\"'").strip()  # 拖进来的路径有空格时会带引号
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve())
        print("  找不到这个文件，请重新把文件拖进来，或粘贴完整路径。")


def ask_platforms() -> list[str]:
    while True:
        raw = ask("  输入数字，可以多选（例如 16 = 抖音+小红书，123456 = 全部）：")
        chosen = [name for key, name in PLATFORMS.items() if key in raw]
        if chosen:
            return chosen
        print("  请输入 1~6 之间的数字。")


def ask_multiline() -> str:
    lines = []
    while True:
        line = input("  > ").rstrip()
        if not line.strip():
            return "\n".join(lines)
        lines.append(line)


def ask_tags(required: bool) -> list[str]:
    while True:
        tags = [t for t in re.split(r"[\s,，、;；#＃]+", ask("  标签：")) if t]
        if tags or not required:
            return tags
        print("  B站投稿至少要 1 个标签，请填一个。")


def ask_tid() -> str:
    while True:
        raw = ask("  B站分区编号（直接回车 = 21 日常）：") or "21"
        if raw.isdigit():
            return raw
        print("  请输入分区的数字编号。")


def parse_time(text: str) -> datetime | None:
    text = text.replace("：", ":").replace("／", "-").replace("/", "-").replace("－", "-")
    text = " ".join(text.split())
    for fmt in ("%Y-%m-%d %H:%M", "%m-%d %H:%M"):
        try:
            when = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return when if fmt.startswith("%Y") else when.replace(year=datetime.now().year)
    return None


def ask_schedule() -> str | None:
    print("  直接回车 = 马上发布")
    print("  定时发布就输入时间，例如 2026-12-05 20:00（建议在 2 小时以后、10 天以内）")
    while True:
        raw = ask("  发布时间：")
        if not raw:
            return None
        when = parse_time(raw)
        if when is None:
            print("  看不懂这个时间，请按 2026-12-05 20:00 这样的格式输入。")
            continue
        gap = when - datetime.now()
        if gap <= timedelta(0):
            print("  这个时间已经过去了，请输入以后的时间。")
            continue
        if gap < timedelta(hours=2) or gap > timedelta(days=10):
            if ask("  提醒：定时太近或太远，有的平台不接受。还是用这个时间吗？输入 y 确定：").lower() != "y":
                continue
        return when.strftime("%Y-%m-%d %H:%M")


def ask_youtube_visibility(schedule: str | None) -> str | None:
    """返回 public / unlisted / private；None = 这次不发 YouTube。"""
    if schedule:
        print("\nYouTube 不支持自动定时发布。")
        choice = ask("  直接回车 = YouTube 先传成「私享」（只有自己能看），之后自己去 YouTube Studio 设时间；"
                     "输入 n = 这次不发 YouTube：")
        return None if choice.lower() == "n" else "private"
    print("\nYouTube 谁能看？")
    print("  直接回车 = 公开   2 = 不公开列出（有链接的人才能看）   3 = 私享（只有自己能看，适合练习）")
    while True:
        choice = ask("  请选择：")
        if choice in YT_VISIBILITY:
            return YT_VISIBILITY[choice]
        print("  请直接回车，或输入 2、3。")


def image_size(path: Path) -> tuple[int, int] | None:
    """读图片宽高（路径里有中文也能读）；打不开返回 None。"""
    try:
        import cv2  # 项目依赖里自带 opencv
        import numpy as np
        image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    except Exception:
        return None
    if image is None:
        return None
    height, width = image.shape[:2]
    return width, height


def ask_image(prompt: str) -> tuple[str, int, int] | None:
    """可选的封面图片：直接回车返回 None，否则返回 (路径, 宽, 高)。"""
    while True:
        raw = ask(prompt).strip("\"'").strip()
        if not raw:
            return None
        path = Path(raw)
        if not path.is_file():
            print("  找不到这个文件，请重新把图片拖进来；不要封面就直接回车。")
        elif path.suffix.lower() not in COVER_EXTS:
            print("  封面请用 JPG 或 PNG 格式的图片。")
        elif (size := image_size(path)) is None:
            print("  这张图片打不开，换一张试试。")
        else:
            return str(path.resolve()), size[0], size[1]


def ask_covers(platforms: list[str]) -> dict[str, str | None]:
    """先要一张封面，自动看是横版还是竖版；所选平台还缺另一种时再问一次。"""
    covers: dict[str, str | None] = {"portrait": None, "landscape": None}
    first = ask_image("  把封面图片拖进这个窗口，再按回车（JPG 或 PNG）；不要封面就直接回车：")
    if first is None:
        return covers
    path, width, height = first
    shape = "横版" if width > height else ("竖版" if height > width else "方形")
    print(f"  这是一张{shape}封面（{width}×{height}）。")
    if width >= height:
        covers["landscape"] = path
    if height >= width:
        covers["portrait"] = path

    want_portrait = [p for p in platforms if p in PORTRAIT_PLATFORMS]
    want_landscape = [p for p in platforms if p in LANDSCAPE_PLATFORMS]
    if covers["portrait"] is None and want_portrait:
        fallback = []
        use_landscape = [p for p in want_portrait if p != "TikTok"]
        if use_landscape:
            fallback.append(f"{'、'.join(use_landscape)}用刚才的横版封面")
        if "TikTok" in want_portrait:
            fallback.append("TikTok 不设封面")
        extra = ask_image(f"  {'、'.join(want_portrait)} 一般用竖版封面（3:4）。有竖版封面就拖进来回车；"
                          f"直接回车 = {'，'.join(fallback)}：")
        if extra:
            covers["portrait"] = extra[0]
    if covers["landscape"] is None and want_landscape:
        extra = ask_image(f"  {'、'.join(want_landscape)} 用横版封面（16:9）。有横版封面就拖进来回车；"
                          "直接回车 = 也用刚才那张竖版封面：")
        if extra:
            covers["landscape"] = extra[0]
        # 直接回车时不填横版位：B站、YouTube 会自动改用竖版那张（见 platform_cover_args），
        # 视频号的 4:3 横版位则留空，免得竖图被裁成横图。

    youtube_cover = (covers["landscape"] or covers["portrait"]) if "YouTube" in platforms else None
    if youtube_cover and Path(youtube_cover).stat().st_size > 2 * 1024 * 1024:
        print("  提醒：YouTube 的封面要小于 2MB，这张太大，YouTube 可能设不上封面（不影响发视频）。")
    return covers


# ---------- 运行命令 ----------

def pretty(argv: list[str]) -> str:
    """显示成「上传说明.md」里的写法（sau / python 开头），方便对照学习。"""
    head = {SAU: "sau", PY: "python"}.get(argv[0], argv[0])
    return subprocess.list2cmdline([head, *argv[1:]])


def run_visible(argv: list[str]) -> int | str:
    print(f"  （实际运行的命令：{pretty(argv)}）\n")
    if DRY_RUN:
        return 0
    try:
        code = subprocess.call(argv, cwd=ROOT)
    except KeyboardInterrupt:
        return STOPPED
    return STOPPED if code in CTRL_C_EXIT_CODES else code


# ---------- 登录 ----------

def check_status(names: list[str]) -> dict[str, str]:
    """同时检查几个平台的登录，返回 {平台: "valid" / "invalid" / 出错说明}。"""
    if DRY_RUN:
        for name in names:
            print(f"  （演示：{pretty(CHECKS[name])}）")
        return {name: "valid" for name in names}
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    procs = {
        name: subprocess.Popen(CHECKS[name], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=env)
        for name in names
    }
    status = {}
    for name, proc in procs.items():
        try:
            out, err = proc.communicate(timeout=240)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            status[name] = "检查超时，稍后再试"
            continue
        lines = [line.strip() for line in out.splitlines()]
        if proc.returncode == 0 and "valid" in lines:
            status[name] = "valid"
        elif "invalid" in lines:
            status[name] = "invalid"
        else:
            status[name] = (err.strip() or out.strip() or f"退出码 {proc.returncode}").splitlines()[-1]
    return status


def show_status(status: dict[str, str]) -> None:
    for name, state in status.items():
        if state == "valid":
            print(f"  {name}：√ 登录有效")
        elif state == "invalid":
            print(f"  {name}：× 没登录或登录已过期，需要重新登录")
        else:
            print(f"  {name}：? 检查出错：{state}")


def login(name: str) -> bool:
    """运行某个平台的登录，然后确认是否真的登录上了。"""
    argv, tip = LOGINS[name]
    print(f"\n  【登录 {name}】{tip}\n")
    if run_visible(argv) == STOPPED:
        print("\n  已停止。")
        return False
    print(f"\n  正在确认 {name} 有没有登录成功……")
    ok = check_status([name])[name] == "valid"
    print(f"  {name}：" + ("√ 登录成功" if ok else "× 还是没登录上（往上翻看提示），可以再试一次"))
    return ok


def ensure_logins(platforms: list[str]) -> list[str]:
    """发之前先查登录：过期的当场重新登录，登不上的这次就不发。返回可以发的平台。"""
    print("\n  先检查这几个平台的登录（同时检查，大约半分钟）……")
    status = check_status(platforms)
    show_status(status)
    ready = []
    for name in platforms:
        state = status[name]
        if state == "valid":
            ready.append(name)
        elif state == "invalid":
            choice = ask(f"\n  {name} 需要重新登录。输入 y = 现在登录；直接回车 = 这次不发 {name}：")
            if choice.lower() == "y" and login(name):
                ready.append(name)
            else:
                print(f"  这次不发 {name}。")
        elif ask(f"\n  {name} 的登录检查出错了（可能是网络问题）。输入 y = 照样发；直接回车 = 这次不发：").lower() == "y":
            ready.append(name)
    return ready


# ---------- 1 发视频 ----------

def upload_flow() -> None:
    print(f"\n{LINE}\n  发视频（中途想放弃，按 Ctrl+C）\n{LINE}")
    steps = iter(range(1, 10))  # 只给实际出现的步骤编号

    print(f"\n【{next(steps)}】视频文件")
    video = ask_file("  把视频文件拖进这个窗口，再按回车（也可以粘贴完整路径）：")

    print(f"\n【{next(steps)}】发到哪些平台？   {PLATFORM_MENU}")
    platforms = ensure_logins(ask_platforms())
    if not platforms:
        print("\n  没有能发的平台了，回到菜单。")
        return
    print(f"\n  这次发：{'、'.join(platforms)}")

    print(f"\n【{next(steps)}】封面")
    covers = ask_covers(platforms)

    print(f"\n【{next(steps)}】标题")
    title = ask_required("  标题：")
    if "抖音" in platforms and len(title) > 30:
        print(f"  提醒：抖音标题最多 30 个字，现在有 {len(title)} 个字，多出来的可能被截掉。")
    if "YouTube" in platforms and len(title) > 100:
        print(f"  提醒：YouTube 标题最多 100 个字，现在有 {len(title)} 个字，多出来的会被截掉。")
    if "小红书" in platforms and len(title) > 20:
        print(f"  提醒：小红书标题最多 20 个字，现在有 {len(title)} 个字，小红书上只会用前 20 个字。")

    desc = ""
    if any(p in platforms for p in SAU_NAMES):
        print(f"\n【{next(steps)}】简介：可以写多行，每行写完按回车；全部写完后，在空行上再按一次回车。中间不要留空行。")
        print("  不需要简介就直接按回车。" + ("（B站必须有简介，不写就用标题代替）" if "B站" in platforms else ""))
        desc = ask_multiline()

    tiktok_caption = title
    if "TikTok" in platforms:
        print("\nTikTok 只有一个文案框，标签会自动加在文案后面。")
        tiktok_caption = ask("  TikTok 文案（直接回车 = 用上面的标题）：") or title

    print(f"\n【{next(steps)}】标签：用空格或逗号隔开，不用写 #。" + ("" if "B站" in platforms else "不要标签就直接按回车。"))
    tags = ask_tags(required="B站" in platforms)
    if "小红书" in platforms and len(tags) > XHS_MAX_TAGS:
        print(f"  提醒：小红书最多 {XHS_MAX_TAGS} 个话题，发小红书时只用前 {XHS_MAX_TAGS} 个。")

    tid = None
    if "B站" in platforms:
        print("\nB站分区，常用的有：\n  " + BILI_TIDS)
        tid = ask_tid()

    draft = False
    if "视频号" in platforms:
        draft = ask("\n视频号只存草稿、先不发出去吗？输入 y = 只存草稿；直接回车 = 正常发布：").lower() == "y"

    print(f"\n【{next(steps)}】什么时候发？")
    schedule = ask_schedule()

    yt_visibility = None
    if "YouTube" in platforms:
        yt_visibility = ask_youtube_visibility(schedule)
        if yt_visibility is None:
            platforms.remove("YouTube")
            print("  这次不发 YouTube。")
            if not platforms:
                print("\n  没有能发的平台了，回到菜单。")
                return

    job = {"video": video, "platforms": platforms, "title": title, "desc": desc,
           "tiktok_caption": tiktok_caption, "tags": tags, "tid": tid, "draft": draft,
           "schedule": schedule, "yt_visibility": yt_visibility, "covers": covers}
    show_summary(job)
    if ask("没问题就输入 y 再按回车开始；输入别的就取消：").lower() != "y":
        print("  已取消，什么都没发。")
        return
    tip = ""
    if yt_visibility == "private":
        tip = "YouTube 传成了私享，只有你自己能看：想公开或定时，去 YouTube Studio 里改。"
    run_uploads(build_commands(job), tip)


def show_summary(job: dict) -> None:
    print(f"\n{LINE}\n  请核对\n{LINE}")
    print(f"  视频：{job['video']}")
    print(f"  平台：{'、'.join(job['platforms'])}")
    print(f"  标题：{job['title']}")
    if job["desc"]:
        print("  简介：" + job["desc"].replace("\n", "\n        "))
    if "TikTok" in job["platforms"]:
        print(f"  TikTok 文案：{job['tiktok_caption']}")
    print(f"  标签：{' '.join('#' + t for t in job['tags']) or '（无）'}")
    if job["tid"] and "B站" in job["platforms"]:
        print(f"  B站分区：{job['tid']}")
    if "视频号" in job["platforms"]:
        print(f"  视频号：{'只存草稿，不发出去' if job['draft'] else '正常发布'}")
    if "YouTube" in job["platforms"]:
        print(f"  YouTube：{YT_VISIBILITY_NAMES[job['yt_visibility']]}")
    if job["covers"]["portrait"] or job["covers"]["landscape"]:
        print("  封面：")
        for name in job["platforms"]:
            print(f"    {name}：{cover_text(name, job['covers'])}")
    else:
        print("  封面：不设（各平台自动从视频里选）")
    when = "马上发布"
    if job["schedule"]:
        when = job["schedule"] + "（定时）"
        if "YouTube" in job["platforms"]:
            when += "；YouTube 不定时，传成私享"
    print(f"  发布时间：{when}")
    print(LINE)


def platform_cover_args(name: str, covers: dict[str, str | None]) -> list[str]:
    """每个平台用哪张封面、对应哪个命令参数。"""
    portrait, landscape = covers["portrait"], covers["landscape"]
    if name in ("抖音", "视频号"):
        args = ["--thumbnail", portrait] if portrait else []    # --thumbnail = 竖版 3:4
        if landscape and (name == "视频号" or not portrait):    # 抖音只用一张，竖版优先
            args += ["--thumbnail-landscape", landscape]
        return args
    if name == "TikTok":
        return ["--thumbnail", portrait] if portrait else []
    if name == "小红书":
        cover = portrait or landscape  # 小红书封面以竖版 3:4 为主，没有就用横版
        return ["--thumbnail", cover] if cover else []
    cover = landscape or portrait  # B站、YouTube
    return ["--thumbnail", cover] if cover else []


def cover_text(name: str, covers: dict[str, str | None]) -> str:
    args = platform_cover_args(name, covers)
    if not args:
        return "不设（平台自动从视频里选）"
    parts = []
    for flag, path in zip(args[::2], args[1::2]):
        label = "横版 " if flag == "--thumbnail-landscape" else ("竖版 " if name in PORTRAIT_PLATFORMS else "")
        parts.append(label + Path(path).name)
    return " + ".join(parts)


def build_commands(job: dict) -> list[tuple[str, list[str], str]]:
    commands = []
    for name in job["platforms"]:
        draft = name == "视频号" and job["draft"]
        if name == "TikTok":
            argv = [PY, "tiktok_upload.py", "--file", job["video"], "--title", job["tiktok_caption"]]
        else:
            argv = [SAU, SAU_NAMES[name], "upload-video", "--account", ACCOUNT,
                    "--file", job["video"], "--title", job["title"]]
            desc = job["desc"] or (job["title"] if name == "B站" else "")
            if desc:
                argv += ["--desc", desc]
            if name == "B站":
                argv += ["--tid", job["tid"]]
            if draft:
                argv.append("--draft")
            if name == "YouTube":
                argv += ["--visibility", job["yt_visibility"]]
        argv += platform_cover_args(name, job["covers"])
        tags = job["tags"][:XHS_MAX_TAGS] if name == "小红书" else job["tags"]
        if tags:
            argv += ["--tags", ",".join(tags)]
        if job["schedule"] and not draft and name != "YouTube":
            argv += ["--schedule", job["schedule"]]

        if draft:
            done_text = "已存草稿"
        elif name == "YouTube":
            done_text = {"public": "已提交发布（公开）", "unlisted": "已上传（不公开列出）",
                         "private": "已上传（私享）"}[job["yt_visibility"]]
        else:
            done_text = "已提交定时发布" if job["schedule"] else "已提交发布"
        commands.append((name, argv, done_text))
    return commands


def run_uploads(commands: list[tuple[str, list[str], str]], tip: str = "") -> None:
    results = []
    try:
        for index, (name, argv, done_text) in enumerate(commands, start=1):
            print(f"\n{LINE}\n  正在发 {name}（第 {index}/{len(commands)} 个）。浏览器在后台操作，请耐心等，别关这个窗口。\n{LINE}")
            if name == "抖音":
                print("  如果抖音要短信验证码：手机收到短信后，在这个窗口输入验证码并按回车。")
            if name == "TikTok":
                print("  如果 TikTok 一直显示 uploading / publishing 超过 10 分钟，按 Ctrl+C 停止。")
            if name == "YouTube":
                print("  YouTube 要等视频完全传上去才会发布，视频大的话要多等一会儿。")
            code = run_visible(argv)
            results.append((name, code, done_text))
            if code == STOPPED:
                break
    except KeyboardInterrupt:
        pass

    print(f"\n{LINE}\n  结果\n{LINE}")
    finished = {name for name, _, _ in results}
    for name, code, done_text in results:
        if code == 0:
            print(f"  {name}：√ {done_text}")
        elif code == STOPPED:
            print(f"  {name}：× 已手动停止")
        else:
            print(f"  {name}：× 出错了（往上翻能看到报错）")
    for name, _, _ in commands:
        if name not in finished:
            print(f"  {name}：没有执行")
    if tip:
        print(f"\n  {tip}")
    print("\n  建议去各平台的作品管理里看一眼，确认已经发出"
          "（定时的会显示待发布；B站、小红书要审核，YouTube 要处理一会儿才能播放）。")


# ---------- 2 检查登录 / 3 重新登录 ----------

def check_logins() -> None:
    print(f"\n{LINE}\n  检查登录状态（所有平台同时检查，大约半分钟到一分钟）\n{LINE}")
    status = check_status(list(CHECKS))
    show_status(status)
    expired = [name for name, state in status.items() if state == "invalid"]
    if expired:
        print(f"\n  需要重新登录：{'、'.join(expired)}。回菜单选 3。")


def relogin() -> None:
    print(f"\n{LINE}\n  登录哪个平台？   {PLATFORM_MENU}\n{LINE}")
    name = PLATFORMS.get(ask("请输入数字（直接回车返回菜单）："))
    if name:
        login(name)


# ---------- 菜单 ----------

def main_menu() -> None:
    actions = {"1": upload_flow, "2": check_logins, "3": relogin}
    while True:
        print(f"\n{LINE}\n  发视频助手{'（演示模式：只显示命令，不会真的发布或登录）' if DRY_RUN else ''}\n{LINE}")
        print("  1  发视频")
        print("  2  检查登录状态")
        print("  3  登录 / 重新登录某个平台")
        print("  0  退出")
        choice = ask("请输入数字后按回车：")
        if choice == "0":
            return
        action = actions.get(choice)
        if action is None:
            print("  请输入 0、1、2 或 3。")
            continue
        try:
            action()
        except KeyboardInterrupt:
            print("\n  已取消，回到菜单。")


if __name__ == "__main__":
    os.chdir(ROOT)
    try:
        ctypes.windll.kernel32.SetConsoleTitleW("发视频助手")
    except Exception:
        pass
    try:
        main_menu()
    except (KeyboardInterrupt, EOFError):
        print()
