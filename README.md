# Proxy API

A Flask-based proxy server for handling M3U8 streaming files and other content with CORS support.

## Features

- Proxy server for streaming content
- M3U8 playlist modification for proper streaming
- CORS headers support
- User-Agent and referer spoofing

## API Endpoints

### GET /proxy
Proxies content from a specified URL.

**Parameters:**
- `url` (required): The URL to proxy

**Example:**
```
GET /proxy?url=https://example.com/stream.m3u8
```

## Deployment on Render

This API is configured to run on [Render](https://dashboard.render.com/web/new) as a web service.

## Local Development

Run the server:
```bash
python 15.py
```

The server will start on port 5000.

## Requirements

- Flask
- requests
- gunicorn (for production)
