import os
import json
import urllib.request
import urllib.error
from flask import Flask, request, jsonify

app = Flask(__name__)

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODELS = [
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-26b-a4b-it",
    "google/gemini-2.5-flash",
]


@app.route("/", methods=["GET"])
def home():
    return jsonify(status="KOSHA AI Proxy is running")


@app.route("/chat", methods=["POST"])
def chat():
    if not OPENROUTER_API_KEY:
        return jsonify(error="Server API key not configured"), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])
    if not messages:
        return jsonify(error="No messages provided"), 400

    last_error = "All AI models are temporarily busy."

    for model_name in MODELS:
        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 1024,
        }
        req = urllib.request.Request(
            OPENROUTER_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "HTTP-Referer": "https://kosha-ai.onrender.com",
                "X-Title": "KOSHA AI Assistant",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                reply = (
                    result.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "Sorry, I couldn't generate a response.")
                )
                return jsonify(reply=reply)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            last_error = f"{model_name} failed ({e.code}): {err_body}"
            continue
        except Exception as e:
            last_error = str(e)
            continue

    return jsonify(error=last_error), 503


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
