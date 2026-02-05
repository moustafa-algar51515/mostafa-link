import json
import os
import ast
import operator as op
from datetime import datetime
from zoneinfo import ZoneInfo
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
VISITS_FILE = DATA_DIR / "visits.json"
CLICKS_FILE = DATA_DIR / "clicks.json"

LINKS = {
    "instagram": "https://www.instagram.com/mostafa_0fff",
    "tiktok": "https://www.tiktok.com/@mostafa_0ff",
    "youtube": "https://youtube.com/@moustafaalgzar9762?si=peOfI6VFpBUtm-gZ&sub_confirmation=1",
    "facebook": "https://www.facebook.com/mostafa.0ffline",
    "whatsapp": "https://wa.me/201001278853",
    "telegram": "https://t.me/mostafa_0ff",
    "telegram_group": "https://t.me/+tqqeSYh0OVE4ODVk",
    "snapchat": "https://www.snapchat.com/add/mostafa_0ff",
    "sarhne": "https://266188052069459.sarhne.com",
    "id": "https://ig-url.igamecj.com/D86y6UC0h372",
    "phone": "tel:+201001278853",
    "email": "mailto:algzarmoustafa@gmail.com",
}


def ensure_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not VISITS_FILE.exists():
        VISITS_FILE.write_text(json.dumps({"count": 0}), encoding="utf-8")
    if not CLICKS_FILE.exists():
        CLICKS_FILE.write_text(json.dumps({}), encoding="utf-8")


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def answer_for(question: str) -> str:
    q = (question or "").lower().strip()
    if not q:
        return "اكتب سؤالك عن الروابط وسارد عليك فورًا."

    def get_cairo_time():
        now = datetime.now(ZoneInfo("Africa/Cairo"))
        return now.strftime("%I:%M %p").replace("AM", "ص").replace("PM", "م")

    def safe_calc(expr: str):
        try:
            node = ast.parse(expr, mode="eval").body
        except Exception:
            return None

        ops = {
            ast.Add: op.add,
            ast.Sub: op.sub,
            ast.Mult: op.mul,
            ast.Div: op.truediv,
            ast.Mod: op.mod,
            ast.Pow: op.pow,
        }

        def _eval(n):
            if isinstance(n, ast.BinOp) and type(n.op) in ops:
                return ops[type(n.op)](_eval(n.left), _eval(n.right))
            if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
                return +_eval(n.operand) if isinstance(n.op, ast.UAdd) else -_eval(n.operand)
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
                return n.value
            raise ValueError("bad")

        try:
            return _eval(node)
        except Exception:
            return None

    intents = [
        {
            "name": "greet",
            "keys": ["ازيك", "عامل ايه", "كيفك", "hello", "hi", "مرحبا", "سلام", "أهلًا", "اهلا", "عامل ايه دلوقتي"],
            "reply": "الحمد لله تمام! وانت عامل إيه؟ لو محتاج أي رابط أو معلومات عن مصطفى أنا جاهز."
        },
        {
            "name": "small_talk",
            "keys": ["اخبارك", "ايه الاخبار", "عامل ايه", "طمنا", "كويس", "تمام؟", "بتعمل ايه"],
            "reply": "كلّه تمام والحمد لله. قولّي تحب تعرف إيه عن مصطفى أو أي رابط تحبّه."
        },
        {
            "name": "about_mostafa",
            "keys": ["معلومات عنك", "قولي عنك", "تحكي عنك", "عرفني عليك", "نبذة", "مين مصطفي ابراهيم", "مين مصطفى إبراهيم"],
            "reply": "مصطفى إبراهيم مغنّي مصري من المحلة الكبرى. بيقدّم محتوى موسيقي ولايف يوميًا الساعة 8:00."
        },
        {
            "name": "about_bot",
            "keys": ["مين انت", "بتعمل ايه", "انت مين", "بوت", "مساعد"],
            "reply": "أنا بوت الروابط هنا علشان أسهّل عليك الوصول لكل حسابات مصطفى إبراهيم وروابطه."
        },
        {
            "name": "thanks",
            "keys": ["شكرا", "تسلم", "ممتاز", "حلو", "تمام", "جميل", "thanks"],
            "reply": "العفو يا صديقي! لو محتاج أي رابط أو مساعدة أنا موجود."
        },
        {
            "name": "live_time",
            "keys": ["لايف", "البث", "live", "وقت البث", "ميعاد اللايف"],
            "reply": "اللايف كل يوم الساعة 8:00 على تيك توك. لو عايز الرابط قولّي: تيك توك."
        },
        {
            "name": "name",
            "keys": ["اسمك", "اسم", "مين مصطفي", "من هو", "من تكون"],
            "reply": "اسمي مصطفى إبراهيم، مغنّي مصري من المحلة الكبرى."
        },
        {
            "name": "city",
            "keys": ["منين", "مدينة", "محلة", "المحلة", "فين ساكن"],
            "reply": "من المحلة الكبرى – مصر."
        },
        {
            "name": "singer",
            "keys": ["مغني", "بتغني", "غنا", "صوت", "اغاني", "محتوى"],
            "reply": "مصطفى إبراهيم مغنّي مصري، ومحتواه موسيقي ولايف يومي."
        },
        {
            "name": "birthday",
            "keys": ["عيد ميلاد", "مواليد", "تاريخ ميلاد", "عيدك", "عيد الميلاد"],
            "reply": "عيد ميلاد مصطفى إبراهيم يوم 18/3."
        },
        {
            "name": "schedule",
            "keys": ["مواعيد", "امتي", "الساعة", "وقت", "متى", "جدول"],
            "reply": "ميعاد اللايف يوميًا الساعة 8:00."
        },
        {
            "name": "contact",
            "keys": ["رقم واتساب", "تواصل", "ابعت", "رسالة", "اكلمك", "اتواصل"],
            "reply": f"أفضل تواصل سريع عبر واتساب: {LINKS['whatsapp']}"
        },
        {
            "name": "time_now",
            "keys": ["الساعة كام", "الوقت كام", "الوقت", "الساعه", "الساعه الان", "الساعة الآن"],
            "reply": f"الوقت الآن في مصر: {get_cairo_time()}"
        },
    ]

    for intent in intents:
        if any(k in q for k in intent["keys"]):
            return intent["reply"]

    if "احسب" in q or any(ch in q for ch in "+-*/^"):
        expr = "".join(ch for ch in q if ch.isdigit() or ch in ".+-*/^() ")
        expr = expr.replace("^", "**").strip()
        result = safe_calc(expr) if expr else None
        if result is None:
            return "قولّي العملية بشكل واضح مثل: احسب 12+5*3"
        if isinstance(result, float):
            result = round(result, 6)
        return f"الناتج = {result}"

    if "انستا" in q or "instagram" in q:
        return f"رابط الانستجرام: {LINKS['instagram']}"
    if "تيك" in q or "tiktok" in q:
        return f"رابط تيك توك: {LINKS['tiktok']}"
    if "يوتيوب" in q or "youtube" in q:
        return f"رابط يوتيوب: {LINKS['youtube']}"
    if "فيس" in q or "facebook" in q:
        return f"رابط فيسبوك: {LINKS['facebook']}"
    if "واتساب" in q or "whatsapp" in q:
        return f"رابط واتساب: {LINKS['whatsapp']}"
    if "تليجرام" in q or "telegram" in q or "تلجرام" in q:
        return f"رابط تليجرام: {LINKS['telegram']}"
    if "جروب" in q or "group" in q:
        return f"رابط جروب التليجرام: {LINKS['telegram_group']}"
    if "سناب" in q or "snap" in q:
        return f"رابط سناب: {LINKS['snapchat']}"
    if "صارحني" in q or "sarhne" in q:
        return f"رابط صارحني: {LINKS['sarhne']}"
    if "الايميل" in q or "email" in q:
        return f"الإيميل: {LINKS['email']}"
    if "رقم" in q or "هاتف" in q or "phone" in q:
        return f"رقم الهاتف: {LINKS['phone']}"
    if "id" in q:
        return f"ID: {LINKS['id']}"
    if "كل الروابط" in q or "links" in q:
        return (
            "روابطي: Instagram {i} | TikTok {t} | YouTube {y} | Facebook {f} | "
            "WhatsApp {w} | Telegram {tg} | Snapchat {s}"
        ).format(
            i=LINKS["instagram"],
            t=LINKS["tiktok"],
            y=LINKS["youtube"],
            f=LINKS["facebook"],
            w=LINKS["whatsapp"],
            tg=LINKS["telegram"],
            s=LINKS["snapchat"],
        )
    return "مش فاهم السؤال بالظبط. اسألني عن: انستجرام/تيك توك/يوتيوب/فيسبوك/واتساب/تليجرام/سناب/صارحني."


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code, data):
        payload = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _send_text(self, code, text, content_type="text/plain; charset=utf-8"):
        payload = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _serve_static(self, path: Path):
        if not path.exists() or not path.is_file():
            return self._send_text(404, "Not Found")
        ext = path.suffix.lower()
        mime = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".svg": "image/svg+xml",
        }.get(ext, "application/octet-stream")
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/visit":
            visits = read_json(VISITS_FILE, {"count": 0})
            visits["count"] = int(visits.get("count", 0)) + 1
            write_json(VISITS_FILE, visits)
            return self._send_json(200, {"count": visits["count"]})

        if parsed.path == "/api/click":
            name = (parse_qs(parsed.query).get("name") or [""])[0].strip()
            if not name:
                return self._send_json(400, {"error": "Missing name"})
            clicks = read_json(CLICKS_FILE, {})
            clicks[name] = int(clicks.get(name, 0)) + 1
            write_json(CLICKS_FILE, clicks)
            return self._send_json(200, {"ok": True, "name": name, "count": clicks[name]})

        if parsed.path == "/api/stats":
            visits = read_json(VISITS_FILE, {"count": 0}).get("count", 0)
            clicks = read_json(CLICKS_FILE, {})
            total_clicks = sum(int(v) for v in clicks.values())
            top_name, top_count = "—", 0
            if clicks:
                top_name, top_count = max(clicks.items(), key=lambda x: x[1])
            return self._send_json(
                200,
                {"visits": visits, "totalClicks": total_clicks, "top": {"name": top_name, "count": top_count}, "clicks": clicks},
            )

        file_path = ROOT / ("index.html" if parsed.path == "/" else parsed.path.lstrip("/"))
        if ROOT not in file_path.resolve().parents and file_path.resolve() != ROOT:
            return self._send_text(404, "Not Found")
        return self._serve_static(file_path)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/ask":
            return self._send_json(404, {"error": "Not Found"})
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
            answer = answer_for(data.get("question", ""))
            return self._send_json(200, {"answer": answer})
        except Exception:
            return self._send_json(400, {"error": "Invalid JSON"})


def main():
    ensure_data()
    port = int(os.getenv("PORT", "3000"))
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Server running on http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
