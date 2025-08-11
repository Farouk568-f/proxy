from flask import Flask, request, Response, make_response
import requests
from urllib.parse import urljoin, quote
import os

app = Flask(__name__)

@app.route('/')
def home():
    return """
    <h1>Proxy API</h1>
    <p>A Flask-based proxy server for handling M3U8 streaming files and other content.</p>
    <h2>Usage:</h2>
    <p><code>/proxy?url=https://example.com/stream.m3u8</code></p>
    """

@app.route('/health')
def health():
    return {"status": "healthy", "service": "proxy-api"}

@app.route('/proxy')
def proxy():
    url = request.args.get("url")
    if not url:
        return "Missing URL", 400

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://111movies.com/",
        "Origin": "https://111movies.com"
    }

    r = requests.get(url, headers=headers, stream=True)
    content_type = r.headers.get("Content-Type", "")

    # إذا الملف m3u8، نعدل المسارات
    if "application/vnd.apple.mpegurl" in content_type or url.endswith(".m3u8"):
        base_url = url.rsplit("/", 1)[0] + "/"
        new_lines = []
        for line in r.text.splitlines():
            if line and not line.startswith("#"):  # روابط فعلية
                absolute_url = urljoin(base_url, line)
                proxied_url = f"/proxy?url={quote(absolute_url, safe='')}"
                new_lines.append(proxied_url)
            else:
                new_lines.append(line)
        new_text = "\n".join(new_lines)
        resp = make_response(new_text)
    else:
        resp = make_response(r.content)

    resp.headers["Content-Type"] = content_type
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, OPTIONS"

    return resp

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
