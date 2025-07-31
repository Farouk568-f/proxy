# APIs Project

## وصف المشروع / Project Description

مشروع APIs يحتوي على خادم FastAPI مع وظائف استخراج البيانات والذكاء الاصطناعي.

This APIs project contains a FastAPI server with web scraping and AI functionality.

## الملفات الرئيسية / Main Files

- `api/index.py` - FastAPI server implementation
- `scraper.py` - Web scraping functionality
- `requirements.txt` - Python dependencies
- `vercel.json` - Vercel deployment configuration

## التثبيت / Installation

```bash
pip install -r requirements.txt
```

## التشغيل / Running

```bash
uvicorn api.index:app --reload
```

## النشر / Deployment

This project is configured for deployment on Vercel. 