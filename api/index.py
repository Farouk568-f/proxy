from http.server import BaseHTTPRequestHandler
import json
import sys
import os
import time
from urllib.parse import parse_qs, urlparse
import io
import contextlib
import http.server
import socketserver

# إضافة المسار الأصلي للكود
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# استيراد الكود الموجود
from scraper import run_scraper

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            # تحليل الاستعلام
            parsed_url = urlparse(self.path)
            query_params = parse_qs(parsed_url.query)
            
            # استخراج المعاملات
            title = query_params.get('title', [None])[0]
            media_type = query_params.get('media_type', [None])[0]
            year = query_params.get('year', [None])[0]
            season = query_params.get('season', [None])[0]
            episode = query_params.get('episode', [None])[0]
            provider = query_params.get('provider', ['1'])[0]
            
            # التحقق من المعاملات المطلوبة
            if not title or not media_type:
                self.send_error_response(400, "Missing required parameters: title and media_type")
                return
            
            if media_type not in ['movie', 'tv']:
                self.send_error_response(400, "media_type must be 'movie' or 'tv'")
                return
            
            # تحويل المعاملات
            year = int(year) if year else None
            season = int(season) if season else None
            episode = int(episode) if episode else None
            
            # تشغيل الكود الأصلي
            with self.capture_stderr() as stderr_output:
                link = run_scraper(title, media_type, year, season, episode, [provider, '2' if provider == '1' else '1'])
            
            # إعداد الاستجابة
            response_data = {
                "success": True,
                "stream_url": link,
                "debug_output": stderr_output.getvalue() if stderr_output else "",
                "timestamp": int(time.time()),
                "note": "This link is fresh and should work immediately",
                "vlc_tips": [
                    "Try opening in browser first (Chrome/Firefox)",
                    "Use VLC with custom User-Agent",
                    "Check if your region is blocked",
                    "Try different media players (MPV, PotPlayer)",
                    "Some servers block VLC - try browser first",
                    "Try using VPN if region is blocked",
                    "Use browser developer tools to check network requests"
                ],
                "alternative_players": [
                    "MPV Media Player",
                    "PotPlayer",
                    "VLC with custom User-Agent",
                    "Browser (Chrome/Firefox)",
                    "Kodi with appropriate addons"
                ],
                "browser_test": "Open the stream_url in your browser first to test"
            }
            
            if not link:
                response_data["success"] = False
                response_data["error"] = "Could not retrieve a valid stream URL from any provider"
            
            self.send_json_response(response_data)
            
        except Exception as e:
            self.send_error_response(500, f"Internal server error: {str(e)}")
    
    def do_POST(self):
        try:
            # قراءة البيانات المرسلة
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            # تحليل JSON
            try:
                data = json.loads(post_data.decode('utf-8'))
            except json.JSONDecodeError:
                self.send_error_response(400, "Invalid JSON data")
                return
            
            # استخراج المعاملات
            title = data.get('title')
            media_type = data.get('media_type')
            year = data.get('year')
            season = data.get('season')
            episode = data.get('episode')
            provider = data.get('provider', '1')
            
            # التحقق من المعاملات المطلوبة
            if not title or not media_type:
                self.send_error_response(400, "Missing required parameters: title and media_type")
                return
            
            if media_type not in ['movie', 'tv']:
                self.send_error_response(400, "media_type must be 'movie' or 'tv'")
                return
            
            # تحويل المعاملات
            year = int(year) if year else None
            season = int(season) if season else None
            episode = int(episode) if episode else None
            
            # تشغيل الكود الأصلي
            with self.capture_stderr() as stderr_output:
                link = run_scraper(title, media_type, year, season, episode, [provider, '2' if provider == '1' else '1'])
            
            # إعداد الاستجابة
            response_data = {
                "success": True,
                "stream_url": link,
                "debug_output": stderr_output.getvalue() if stderr_output else "",
                "timestamp": int(time.time()),
                "note": "This link is fresh and should work immediately",
                "vlc_tips": [
                    "Try opening in browser first (Chrome/Firefox)",
                    "Use VLC with custom User-Agent",
                    "Check if your region is blocked",
                    "Try different media players (MPV, PotPlayer)",
                    "Some servers block VLC - try browser first",
                    "Try using VPN if region is blocked",
                    "Use browser developer tools to check network requests"
                ],
                "alternative_players": [
                    "MPV Media Player",
                    "PotPlayer",
                    "VLC with custom User-Agent",
                    "Browser (Chrome/Firefox)",
                    "Kodi with appropriate addons"
                ],
                "browser_test": "Open the stream_url in your browser first to test"
            }
            
            if not link:
                response_data["success"] = False
                response_data["error"] = "Could not retrieve a valid stream URL from any provider"
            
            self.send_json_response(response_data)
            
        except Exception as e:
            self.send_error_response(500, f"Internal server error: {str(e)}")
    
    def send_json_response(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def send_error_response(self, status_code, message):
        self.send_response(status_code)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        error_data = {
            "success": False,
            "error": message
        }
        self.wfile.write(json.dumps(error_data, ensure_ascii=False).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    @contextlib.contextmanager
    def capture_stderr(self):
        """التقاط stderr للاستخدام في الاستجابة"""
        stderr_buffer = io.StringIO()
        old_stderr = sys.stderr
        sys.stderr = stderr_buffer
        try:
            yield stderr_buffer
        finally:
            sys.stderr = old_stderr

# للعمل مع Render كـ web server
if __name__ == "__main__":
    PORT = int(os.environ.get('PORT', 8080))
    
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"Server running on port {PORT}")
        httpd.serve_forever() 