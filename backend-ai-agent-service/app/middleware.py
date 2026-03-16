import time
from fastapi import Request, Response
from loguru import logger

async def log_middleware(request: Request, call_next):
    logger.info("Logging middleware is called.")
    start_time = time.time()
    logger.info(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"Response status: {response.status_code} ({process_time:.2f}s)")
    if "stream" not in str(request.url):
        response_body = b''
        async for chunk in response.body_iterator:
            response_body += chunk
        logger.info(f"Response body: {response_body.decode('utf-8')}")
        return Response(content=response_body, status_code=response.status_code, headers=dict(response.headers), media_type=response.media_type)
    return response
