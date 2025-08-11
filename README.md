# Proxy

A Flask-based proxy server for handling M3U8 streaming files and other content with CORS support.

## Features

- Proxy server for streaming content
- M3U8 playlist modification for proper streaming
- CORS headers support
- User-Agent and referer spoofing

## Usage

Run the server:
```bash
python 15.py
```

The server will start on port 5000. Use the `/proxy` endpoint with a `url` parameter to proxy content.

## Example

```
http://localhost:5000/proxy?url=https://example.com/stream.m3u8
```

## Requirements

- Flask
- requests
