"""FastAPI production adapter and OpenAPI document."""
from functools import partial
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from .http import PUBLIC_ROUTES, origins, respond
from .service import Service

service=Service()
app=FastAPI(title="VolunteerRoute API",version="0.1.0",description="Планування автомобільних маршрутів. Приватні методи потребують Bearer-токена.")
app.add_middleware(CORSMiddleware,allow_origins=origins(),allow_methods=["GET","POST","PATCH","DELETE"],
                   allow_headers=["Authorization","Content-Type"])

async def endpoint(request: Request):
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>100_000:
            return Response(b'{"detail":"Request too large"}',status_code=413,media_type="application/json")
    status,payload,media=await run_in_threadpool(respond,service,request.method,request.url.path,request.url.query,
        body,request.headers.get("Authorization",""),request.client.host if request.client else "")
    return Response(payload,status_code=status,media_type=media,
                    headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

def make_endpoint(with_id):
    if with_id:
        async def run(request: Request,id: str):
            return await endpoint(request)
    else:
        async def run(request: Request):
            return await endpoint(request)
    return run

public={"/health","/profiles","/demo/calculate","/auth/register","/auth/login","/auth/recover","/auth/reset"}
for path,methods in PUBLIC_ROUTES.items():
    for method in methods:
        docs={} if path in public else {"security":[{"BearerAuth":[]}]}
        if method in ("POST","PATCH","DELETE"):
            docs["requestBody"]={"content":{"application/json":{"schema":{"type":"object","additionalProperties":True}}}}
        app.add_api_route(path if path=="/health" else "/api/v1"+path,make_endpoint("{id}" in path),
                          methods=[method],name=method+" "+path,openapi_extra=docs)

default_openapi=app.openapi
def openapi():
    schema=default_openapi()
    schema.setdefault("components",{}).setdefault("securitySchemes",{})["BearerAuth"]={"type":"http","scheme":"bearer"}
    return schema

app.openapi=openapi
