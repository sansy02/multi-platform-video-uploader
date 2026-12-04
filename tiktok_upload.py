"""发布视频到 TikTok（项目没有 `sau tiktok` 命令，这是对 uploader/tk_uploader 的简单封装）。

用法：
  .venv\Scripts\python.exe tiktok_upload.py --file "D:\videos\a.mp4" --title "文案" --tags travel,vlog
  定时发布：加 --schedule "2026-12-05 20:00"
  封面：    加 --thumbnail "D:\cover.png"（竖版；设不上会用 TikTok 默认封面继续发）
  看浏览器操作过程：加 --headed
  只检查登录：.venv\Scripts\python.exe tiktok_upload.py --check（显示 valid 或 invalid）

TikTok 只有一个文案框：先写入 --title 的内容，再把 --tags 逐个写成 #标签，没有单独的简介。
先用 tiktok_login.py 登录，登录信息存在 cookies/tk_uploader/account.json。
"""
import argparse
import asyncio
import re
import time
from datetime import datetime
from pathlib import Path

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright

from conf import BASE_DIR
import uploader.tk_uploader.main_chrome as tk
from utils.base_social_media import set_init_script

# conf.py 里 LOCAL_CHROME_PATH 默认是空字符串，playwright 会把它当成路径 "." 导致浏览器启动失败。
# 这里改成 None，让 TikTok 使用已安装的 Chromium；不影响其他平台。
if not tk.LOCAL_CHROME_PATH:
    tk.LOCAL_CHROME_PATH = None

ACCOUNT_FILE = Path(BASE_DIR) / "cookies" / "tk_uploader" / "account.json"
STUDIO_UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload?lang=en"
CONTENT_CHECK_DIALOG = "Turn on automatic content checks?"
POST_BUTTON = 'button[data-e2e="post_video_button"]'


async def login_ok(account_file: Path) -> bool:
    """用保存的登录信息打开 TikTok Studio 上传页，看是否真的进得去。

    项目自带的 tk.cookie_auth() 找的是 TikTok 旧版登录页的 class 名，几乎总是报 "valid"，
    所以这里直接看结果：登录有效会停在上传页、页面上有选择视频的输入框；失效会被带去 /login。
    """
    if not account_file.exists():
        return False
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=tk.LOCAL_CHROME_HEADLESS, executable_path=tk.LOCAL_CHROME_PATH)
        try:
            context = await set_init_script(await browser.new_context(storage_state=str(account_file)))
            page = await context.new_page()
            await page.goto(STUDIO_UPLOAD_URL, timeout=90_000)
            try:
                await page.wait_for_load_state("networkidle", timeout=30_000)
            except PlaywrightTimeoutError:
                pass  # TikTok 的后台请求可能一直不停，页面本身已经能用
            await page.wait_for_timeout(3_000)
            return "/login" not in page.url and await page.locator('input[type="file"]').count() > 0
        finally:
            await browser.close()


def check_login() -> bool | None:
    """True / False = 登录有效 / 已失效；None = 打不开 TikTok（已打印原因）。"""
    try:
        return asyncio.run(login_ok(ACCOUNT_FILE))
    except PlaywrightError as exc:
        print(f"打不开 TikTok，请检查网络后再试。（{str(exc).splitlines()[0]}）")
        return None


class SafeCoverTiktokVideo(tk.TiktokVideo):
    """项目自带的封面步骤一旦找不到按钮，就会让整条 TikTok 发布失败。
    这里改成：封面设不上，就关掉可能还开着的封面窗口，用 TikTok 默认封面继续发。"""

    async def upload_thumbnails(self, page):
        try:
            await super().upload_thumbnails(page)
            print("TikTok 封面已设置")
        except Exception as exc:
            reason = (str(exc).splitlines() or [type(exc).__name__])[0]
            print(f"TikTok 封面没设置成功，这次用默认封面继续发布。（{reason}）")
            try:
                cancel = self.locator_base.locator("div.cover-edit-panel:not(.hide-panel)").get_by_role(
                    "button", name="Cancel")
                if await cancel.count():
                    await cancel.first.click(timeout=3000)
            except Exception:
                pass
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(1000)


class TikTokUploadVideo(SafeCoverTiktokVideo):
    """按 2026 年 12 月的 TikTok Studio 上传页修好的发布流程。

    原流程在选好视频后，会被 TikTok 新弹出的「Turn on automatic content checks?」窗口挡住文案框，
    点不到就失败（日志里只看得到 "Neither iframe nor div appeared"）。这里：
    - 直接把视频交给上传页的 input[type=file]，不再找旧版页面结构；
    - 遇到这个窗口就点 Cancel（只是关掉，不改账号设置），新手提示点 Got it；
    - 文案填完核对一遍；等上传、等发布都有时间上限，不会无限空转；
    - 点了 Post 却等不到结果时提示先去 TikTok 看看，避免重复发布。
    """

    async def dismiss_popups(self, page) -> None:
        dialog = page.locator('div[role="dialog"]').filter(has_text=CONTENT_CHECK_DIALOG).first
        if await dialog.count() and await dialog.is_visible():
            await dialog.get_by_role("button", name="Cancel", exact=True).click(timeout=5_000)
            await dialog.wait_for(state="hidden", timeout=5_000)
            tk.tiktok_logger.info("已关掉 TikTok 的「自动内容检查」提示（点的是 Cancel，不改账号设置）")
        # 新手引导（react-joyride）：它的半透明遮罩会挡住「Edit cover」等按钮，可能连着好几步
        got_it = page.locator("div.tutorial-tooltip__footer button").filter(has_text="Got it").first
        for _ in range(5):
            if not (await got_it.count() and await got_it.is_visible()):
                break
            await got_it.click(timeout=5_000)
            await page.wait_for_timeout(800)

    async def upload_thumbnails(self, page):
        """封面：Edit cover → Upload cover → 选图片 → Save。设不上就关掉编辑器，用 TikTok 默认封面继续发。"""
        try:
            cover_box = page.locator("div.cover-container").first
            for _ in range(90):  # 视频刚传完时封面还在 Processing / Loading，这时点「Edit cover」没反应
                text = await cover_box.inner_text() if await cover_box.count() else ""
                if "Processing" not in text and "Loading" not in text:
                    break
                await page.wait_for_timeout(1_000)
            upload_cover = page.get_by_text("Upload cover", exact=True).first
            for attempt in range(3):
                await self.dismiss_popups(page)
                try:
                    await page.get_by_text("Edit cover", exact=True).first.click(timeout=10_000)
                    await upload_cover.wait_for(state="visible", timeout=10_000)
                    break
                except PlaywrightTimeoutError:
                    if attempt == 2:
                        raise
                    await page.wait_for_timeout(2_000)
            await upload_cover.click(timeout=15_000)
            image_input = page.locator('input[type="file"][accept*="image"]').first
            await image_input.wait_for(state="attached", timeout=15_000)
            await image_input.set_input_files(self.thumbnail_path)
            await image_input.wait_for(state="detached", timeout=30_000)  # 图片放进编辑器后这个输入框会消失
            await page.wait_for_timeout(1_500)
            header = page.locator("div.cover-editor-header")
            await header.get_by_role("button", name="Save", exact=True).click(timeout=10_000)
            await page.locator("div.cover-editor-container").first.wait_for(state="hidden", timeout=20_000)
            tk.tiktok_logger.info("[-] 封面已设置")
        except Exception as exc:
            reason = (str(exc).splitlines() or [type(exc).__name__])[0]
            tk.tiktok_logger.warning(f"封面没设置成功，这次用 TikTok 默认封面继续发布。（{reason}）")
            try:
                cancel = page.locator("div.cover-editor-header").get_by_role("button", name="Cancel", exact=True)
                if await cancel.count() and await cancel.first.is_visible():
                    await cancel.first.click(timeout=3_000)
            except Exception:
                pass
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(1_000)

    async def upload(self, playwright) -> None:
        browser = await playwright.chromium.launch(headless=self.headless, executable_path=self.local_executable_path)
        context = await browser.new_context(storage_state=str(self.account_file))
        try:
            page = await context.new_page()
            self.page = page
            await page.goto(STUDIO_UPLOAD_URL, timeout=90_000)
            tk.tiktok_logger.info(f"[+] 开始上传 {Path(self.file_path).name}")
            file_input = page.locator('input[type="file"]').first
            await file_input.wait_for(state="attached", timeout=60_000)
            self.locator_base = page.locator("body")
            await file_input.set_input_files(self.file_path)

            await self.add_title_tags(page)
            await self.detect_upload_status(page)
            if self.thumbnail_path:
                await self.upload_thumbnails(page)
            if self.publish_date != 0:
                await self.set_schedule_time(page, self.publish_date)
            await self.click_publish(page)
            await context.storage_state(path=str(self.account_file))
        finally:
            await context.close()
            await browser.close()

    async def add_title_tags(self, page):
        editor = page.locator("div.public-DraftEditor-content").first
        await editor.wait_for(state="visible", timeout=120_000)
        await page.wait_for_timeout(4_000)  # 内容检查的提示窗口在选好视频约 2 秒后才弹出来
        expected = "".join(self.title.split())[:8]
        for _ in range(3):
            await self.dismiss_popups(page)
            try:
                await super().add_title_tags(page)
            except PlaywrightTimeoutError:
                continue  # 多半是又有窗口挡住了，关掉再来
            if expected in "".join((await editor.inner_text()).split()):
                tk.tiktok_logger.info("[-] 文案已填好")
                return
        raise RuntimeError("TikTok 文案填不进去，可能有新的弹窗挡住了，这次没有发布。加 --headed 看一下浏览器里的情况。")

    async def set_schedule_time(self, page, publish_date):
        """定时：选 Schedule →（TikTok 会问一次）Allow → 选日期 → 选时间，最后读回页面上的值核对。

        TikTok 的分钟只能选 5 的倍数，这里往下取整（20:07 → 20:05）。核对不上就报错停下，绝不按错的时间发。
        """
        await self.dismiss_popups(page)
        await page.locator('[data-e2e="schedule_container"]').get_by_text("Schedule", exact=True).click(timeout=10_000)
        allow = page.locator('div[role="dialog"]').filter(has_text="scheduled posting").get_by_role(
            "button", name="Allow", exact=True).first
        try:
            await allow.wait_for(state="visible", timeout=5_000)
            await allow.click(timeout=5_000)  # 「允许把视频先存在 TikTok 服务器上，到点再发」——选了定时才会点
        except PlaywrightTimeoutError:
            pass
        if await page.locator('input[name="postSchedule"][value="schedule"]').get_attribute("aria-checked") != "true":
            raise RuntimeError("TikTok 没切换到定时发布（Schedule），这次没有发布。")
        triggers = page.locator("div.schedule-picker div.Picker__trigger")
        await triggers.nth(1).wait_for(state="visible", timeout=10_000)

        # 日期：翻到目标月份，点那一天
        await triggers.nth(0).click(timeout=5_000)
        panel = page.locator("div.DatePicker__panel").first
        await panel.wait_for(state="visible", timeout=5_000)
        for _ in range(13):
            month = await panel.locator("button.DatePicker__titleMonth").inner_text()
            year = await panel.locator("button.DatePicker__titleYear").inner_text()
            shown = datetime.strptime(f"{month.strip()} {year.strip()}", "%B %Y")
            diff = (publish_date.year - shown.year) * 12 + publish_date.month - shown.month
            if diff == 0:
                break
            await panel.get_by_role("button", name="Next month" if diff > 0 else "Previous month").click(timeout=5_000)
            await page.wait_for_timeout(300)
        day = panel.locator('button.DatePicker__day[data-outside="false"]').filter(
            has_text=re.compile(rf"^\s*{publish_date.day}\s*$")).first
        if not await day.count() or await day.get_attribute("data-disabled") == "true":
            raise RuntimeError(f"TikTok 不能定在 {publish_date:%Y-%m-%d}（最多提前 10 天，也不能是过去的日期）。这次没有发布。")
        await day.click(timeout=5_000)
        await page.wait_for_timeout(500)
        if await panel.is_visible():
            await page.keyboard.press("Escape")

        # 时间：左列小时、右列分钟
        minute = publish_date.minute - publish_date.minute % 5
        await triggers.nth(1).click(timeout=5_000)
        time_panel = page.locator("div.TimePicker__panel").first
        await time_panel.wait_for(state="visible", timeout=5_000)
        columns = time_panel.get_by_role("listbox")
        for column, value in ((columns.nth(0), publish_date.hour), (columns.nth(1), minute)):
            option = column.get_by_role("option").filter(has_text=re.compile(rf"^\s*{value:02d}\s*$")).first
            if not await option.count() or await option.get_attribute("data-disabled") == "true":
                raise RuntimeError(f"TikTok 不能定在 {publish_date:%Y-%m-%d} {publish_date.hour:02d}:{minute:02d}"
                                   "（至少要比现在晚 15 分钟）。这次没有发布。")
            await option.click(timeout=5_000)
            await page.wait_for_timeout(300)
        if await time_panel.is_visible():
            await page.keyboard.press("Escape")

        shown_date = (await triggers.nth(0).locator("span.Picker__value").inner_text()).strip()
        shown_time = (await triggers.nth(1).locator("span.Picker__value").inner_text()).strip()
        want_date = f"{publish_date:%b} {publish_date.day}, {publish_date.year}"
        want_time = f"{publish_date.hour:02d}:{minute:02d}"
        if (shown_date, shown_time) != (want_date, want_time):
            raise RuntimeError(f"TikTok 定时没设对：页面上是 {shown_date} {shown_time}，应该是 {want_date} {want_time}。"
                               "这次没有发布。")
        tk.tiktok_logger.info(f"[-] 定时已设为 {shown_date} {shown_time}（TikTok 页面上的时区）")

    async def detect_upload_status(self, page):
        post = page.locator(POST_BUTTON).first
        deadline = time.monotonic() + 30 * 60
        while time.monotonic() < deadline:
            await self.dismiss_popups(page)
            if await post.count() and await post.is_enabled() and await post.get_attribute("aria-disabled") != "true":
                tk.tiktok_logger.info("[-] 视频已传完")
                return
            if await page.locator('button[aria-label="Select file"]').count():
                await self.handle_upload_error(page)  # 原代码的出错重传
            tk.tiktok_logger.info("[-] 视频上传中……")
            await asyncio.sleep(2)
        raise RuntimeError("TikTok 视频 30 分钟还没传完，这次没有发布。请检查网络后再发一次。")

    async def click_publish(self, page):
        await self.dismiss_popups(page)
        await page.locator(POST_BUTTON).first.click(timeout=30_000)
        tk.tiktok_logger.info("[-] 已点 Post，等 TikTok 发布")
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if "/tiktokstudio/content" in page.url:  # 发布成功后 TikTok 会跳到作品管理页
                tk.tiktok_logger.success("[-] TikTok 发布成功")
                return
            post_now = page.locator('div[role="dialog"] button').filter(has_text="Post now").first
            if await post_now.count() and await post_now.is_visible():
                await post_now.click(timeout=5_000)  # 有时会再问一次「现在发布？」
            await asyncio.sleep(1)
        raise RuntimeError("点了 Post，但 3 分钟内没等到 TikTok 跳转到作品管理页。"
                           "先去 TikTok 看看有没有发出去，别直接重发，以免发两条。")


def main() -> int:
    parser = argparse.ArgumentParser(description="上传一个视频到 TikTok")
    parser.add_argument("--file", help="视频文件路径（mp4），上传时必填")
    parser.add_argument("--title", help="文案（TikTok 的整段文案都写在这里），上传时必填")
    parser.add_argument("--tags", default="", help="标签，用英文逗号分隔，不用写 #，例如 travel,vlog")
    parser.add_argument("--schedule", help='定时发布时间，格式 "YYYY-MM-DD HH:MM"；不填就立即发布')
    parser.add_argument("--thumbnail", help="封面图片路径（可选）")
    parser.add_argument("--headed", action="store_true", help="显示浏览器窗口（想看过程或排查问题时用）")
    parser.add_argument("--check", action="store_true", help="只检查登录是否有效（显示 valid 或 invalid），不上传")
    args = parser.parse_args()
    if args.headed:
        tk.LOCAL_CHROME_HEADLESS = False  # login_ok 和 TiktokVideo 都在运行时读取这个值

    if args.check:
        ok = check_login()
        if ok is not None:
            print("valid" if ok else "invalid")
        return 0 if ok else 1

    if not args.file or not args.title:
        parser.error("上传需要 --file 和 --title")
    video = Path(args.file).resolve()
    if not video.is_file():
        parser.error(f"找不到视频文件：{video}")
    try:
        publish_date = datetime.strptime(args.schedule, "%Y-%m-%d %H:%M") if args.schedule else 0
    except ValueError:
        parser.error('--schedule 的格式是 "YYYY-MM-DD HH:MM"，例如 "2026-12-05 20:00"')
    thumbnail = str(Path(args.thumbnail).resolve()) if args.thumbnail else None
    tags = [t.strip().lstrip("#") for t in args.tags.split(",") if t.strip()]

    ok = check_login()
    if ok is None:
        return 1
    if not ok:
        print("TikTok 登录已失效，请先重新登录：.venv\\Scripts\\python.exe tiktok_login.py")
        return 1

    app = TikTokUploadVideo(args.title, str(video), tags, publish_date, str(ACCOUNT_FILE), thumbnail)
    asyncio.run(app.main())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
