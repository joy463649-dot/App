import asyncio
import os
from aiohttp import web
import main as bot_main

async def start_247_web_system():
    # আগে থেকে সেভ থাকা বট ও স্কোয়াড অটো-লোড করে ব্যাকগ্রাউন্ডে চালু করবে
    started = await bot_main._load_and_start_existing_bots()
    bot_main.bot_state.log(f"24/7 Web Engine Booted | Auto-loaded bots: {started}", "success")

    # main.py-এর বিল্ট-ইন ওয়েব অ্যাপ চালু করা
    app = bot_main.create_web_app()
    port = int(os.environ.get("PORT", bot_main.WEB_PORT))

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    print(f"🚀 RCX Web Panel Running 24/7 at http://0.0.0.0:{port}")
    while True:
        await asyncio.sleep(3600)

if __name__ == "__main__":
    try:
        asyncio.run(start_247_web_system())
    except KeyboardInterrupt:
        print("Server stopped.")
