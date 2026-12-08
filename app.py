import os
import sys
import subprocess
import threading
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")

PROCESS = None
LOGS = []
IS_RUNNING = False


def add_log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    LOGS.append(line)
    if len(LOGS) > 150:
        LOGS.pop(0)
    print(line, flush=True)


def stream_output(proc):
    global IS_RUNNING
    try:
        for raw_line in iter(proc.stdout.readline, ""):
            if not raw_line:
                break
            clean = raw_line.rstrip()
            if clean:
                add_log(clean)
    except Exception as e:
        add_log(f"লগ রিড এরর: {e}")
    finally:
        proc.wait()
        IS_RUNNING = False
        add_log("main.py প্রসেস শেষ হয়েছে বা বন্ধ হয়েছে।")


@app.route("/api/status", methods=["GET"])
def status():
    alive = PROCESS is not None and PROCESS.poll() is None
    return jsonify({
        "running": IS_RUNNING and alive,
        "logs": LOGS[-50:]
    })


@app.route("/api/start", methods=["POST"])
def start_main():
    global PROCESS, IS_RUNNING

    if PROCESS is not None and PROCESS.poll() is None:
        return jsonify({"success": False, "message": "main.py ইতিমধ্যেই ব্যাকগ্রাউন্ডে চলছে!"})

    if not os.path.exists(MAIN_SCRIPT):
        return jsonify({"success": False, "message": f"main.py পাওয়া যায়নি: {MAIN_SCRIPT}"})

    data = request.json or {}
    bot_choice = str(data.get("bot_choice", "1")).strip()      # "1" = 4 bots, "2" = 8 bots
    region_choice = str(data.get("region_choice", "1")).strip() # "1" = BD, "2" = India
    guild_id = str(data.get("guild_id", "")).strip()

    # main.py যে ক্রমে input() চায়, ঠিক সেই ক্রমে ইনপুট সাজানো
    inputs = [bot_choice, region_choice]
    if guild_id:
        inputs.append(guild_id)
    stdin_payload = "\n".join(inputs) + "\n"

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["GLORY_BOT_CHOICE"] = bot_choice
    env["GLORY_REGION_CHOICE"] = region_choice
    env["GLORY_GUILD_ID"] = guild_id

    try:
        PROCESS = subprocess.Popen(
            [sys.executable, "-u", MAIN_SCRIPT],
            cwd=BASE_DIR,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            env=env
        )
        IS_RUNNING = True
        add_log(f"শুরু হচ্ছে -> বট অপশন: {bot_choice} | রিজিয়ন অপশন: {region_choice} | গিল্ড: {guild_id or 'N/A'}")

        PROCESS.stdin.write(stdin_payload)
        PROCESS.stdin.flush()

        threading.Thread(target=stream_output, args=(PROCESS,), daemon=True).start()
        return jsonify({"success": True, "message": "কমান্ড পাঠানো হয়েছে ও main.py চালু হয়েছে!"})
    except Exception as e:
        IS_RUNNING = False
        return jsonify({"success": False, "message": f"চালু করা যায়নি: {e}"})


@app.route("/api/stop", methods=["POST"])
def stop_main():
    global PROCESS, IS_RUNNING
    if PROCESS is not None and PROCESS.poll() is None:
        PROCESS.terminate()
        add_log("স্টপ কমান্ড পাঠানো হয়েছে।")
    IS_RUNNING = False
    return jsonify({"success": True, "message": "প্রসেস বন্ধ করা হয়েছে।"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
