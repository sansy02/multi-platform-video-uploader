"""TikTok 登录（会弹出浏览器窗口）。

用法：.venv\Scripts\python.exe tiktok_login.py
1. 在弹出的浏览器里登录 TikTok，用什么方式登录都行。
2. 登录好、能看到自己的账号后，点 "Playwright Inspector" 窗口左上角的 Resume（▶），
   登录信息就会保存到 cookies/tk_uploader/account.json。

项目自带的 examples/get_tk_cookie.py 跟随 conf.py 的 LOCAL_CHROME_HEADLESS（默认不显示窗口），
那样看不到浏览器、没法登录；这个脚本只在登录这一步强制显示窗口，上传仍按 conf.py 的设置。
"""
import asyncio
from pathlib import Path

from conf import BASE_DIR
import uploader.tk_uploader.main_chrome as tk

tk.LOCAL_CHROME_HEADLESS = False  # 登录这一步需要看得见窗口

account_file = Path(BASE_DIR) / "cookies" / "tk_uploader" / "account.json"
account_file.parent.mkdir(parents=True, exist_ok=True)

asyncio.run(tk.get_tiktok_cookie(str(account_file)))
print(f"TikTok 登录信息已保存：{account_file}")
