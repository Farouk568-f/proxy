# Media Scraper API

API لاستخراج روابط البث المباشر من مواقع الأفلام والمسلسلات العربية.

## النشر على Render (مفضل)

1. قم برفع جميع الملفات إلى مستودع Git
2. اربط المستودع بـ Render
3. سيتم النشر تلقائياً

### خطوات النشر على Render:

1. اذهب إلى [render.com](https://render.com)
2. سجل دخول بحساب GitHub
3. اضغط **"New +"** ثم **"Web Service"**
4. اختر المستودع `12spapi`
5. املأ البيانات:
   - **Name:** media-scraper-api
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python api/index.py`
6. اضغط **"Create Web Service"**

## استخدام الـ API

### GET Request

```
GET /api?title=اسم_الفلم&media_type=movie&year=2023
```

### POST Request

```json
POST /api
Content-Type: application/json

{
  "title": "اسم الفلم",
  "media_type": "movie",
  "year": 2023,
  "season": 1,
  "episode": 5,
  "provider": "1"
}
```

## المعاملات

- `title` (مطلوب): اسم الفلم أو المسلسل
- `media_type` (مطلوب): نوع المحتوى - `movie` أو `tv`
- `year` (اختياري): سنة الإنتاج
- `season` (اختياري): رقم الموسم (للمسلسلات)
- `episode` (اختياري): رقم الحلقة (للمسلسلات)
- `provider` (اختياري): مزود المحتوى - `1` (EgyDead) أو `2` (CimaWbas)

## الاستجابة

```json
{
  "success": true,
  "stream_url": "https://example.com/stream.m3u8",
  "debug_output": "معلومات التصحيح..."
}
```

## أمثلة الاستخدام

### فيلم
```
GET /api?title=الأسد الملك&media_type=movie&year=2019
```

### مسلسل - حلقة محددة
```
GET /api?title=لعبة العرش&media_type=tv&season=1&episode=5
```

### مسلسل - الموسم كاملاً
```
GET /api?title=براكنغ باد&media_type=tv&season=1
``` 