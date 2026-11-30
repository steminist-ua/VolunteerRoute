import json
import logging
import os
from pathlib import Path
from socketserver import ThreadingMixIn
from urllib.parse import parse_qs
from wsgiref.simple_server import WSGIServer, WSGIRequestHandler, make_server

from .routing import NoRoute, ProviderUnavailable
from .service import Error, Service

logger=logging.getLogger("volunteerroute")
ROOT=Path(__file__).resolve().parents[2]
PUBLIC_ROUTES = {
    "/health":["GET"], "/profiles":["GET"], "/demo/calculate":["POST"],
    "/auth/register":["POST"], "/auth/login":["POST"], "/auth/logout":["POST"],
    "/auth/recover":["POST"], "/auth/reset":["POST"], "/users/me":["GET","PATCH","DELETE"],
    "/geocode/search":["GET"], "/geocode/reverse":["GET"], "/routes/calculate":["POST"],
    "/routes":["GET","POST"], "/routes/{id}":["GET","PATCH","DELETE"], "/routes/{id}/duplicate":["POST"],
    "/routes/{id}/export":["GET"], "/history":["GET"], "/history/{id}":["GET"],
    "/history/{id}/export":["GET"], "/templates":["GET","POST"], "/templates/{id}":["GET","PATCH","DELETE"],
    "/templates/{id}/duplicate":["POST"], "/analytics":["GET"], "/admin/overview":["GET"], "/admin/users/{id}":["PATCH"]
}

def respond(service,method,path,query,body,auth,ip):
    try:
        args={k:v[-1] for k,v in parse_qs(query,max_num_fields=40).items()}
        payload=json.loads(body) if body else {}
        if not isinstance(payload,dict):
            raise Error(422,"Очікується JSON-об’єкт.")
        token=auth.removeprefix("Bearer ") if auth.startswith("Bearer ") and len(auth)<160 else ""
        result=service.dispatch(method,path,args,payload,token,ip)
        if isinstance(result,str):
            return 200,result.encode("utf-8-sig"),"text/csv; charset=utf-8"
        return 200,json.dumps(result,ensure_ascii=False,allow_nan=False).encode(),"application/geo+json" if args.get("format")=="geojson" else "application/json"
    except Error as exc:
        status,message=exc.status,exc.message
    except NoRoute as exc:
        status,message=422,str(exc)
    except ProviderUnavailable as exc:
        status,message=503,str(exc)
    except (ValueError,TypeError,OverflowError) as exc:
        status,message=422,"Перевірте формат даних."
        if isinstance(exc,ValueError) and str(exc).startswith(("Принаймні","Укажіть")):
            message=str(exc)
    except Exception as exc:
        logger.error("Unhandled request error: %s",type(exc).__name__)
        status,message=500,"Внутрішня помилка сервера."
    if status in (500,503):
        try:
            service.record_fault("internal" if status==500 else "provider_unavailable")
        except Exception as exc:
            logger.error("Could not record service event: %s",type(exc).__name__)
    return status,json.dumps({"detail":message},ensure_ascii=False).encode(),"application/json"

def origins():
    return [o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

class QuietHandler(WSGIRequestHandler):
    def log_request(self,code="-",size="-"):
        path=self.path.split("?",1)[0].split("/")
        logger.info("%s %s %s",self.command,"/".join(path[:4]),code)

class LocalServer(ThreadingMixIn,WSGIServer):
    daemon_threads=True

def application(service):
    def app(env,start_response):
        from http import HTTPStatus
        path,method=env["PATH_INFO"],env["REQUEST_METHOD"]
        origin=env.get("HTTP_ORIGIN","")
        headers=[("X-Content-Type-Options","nosniff"),("Referrer-Policy","strict-origin-when-cross-origin")]
        if origin in origins():
            headers.extend([("Access-Control-Allow-Origin",origin),("Vary","Origin"),
                ("Access-Control-Allow-Methods","GET, POST, PATCH, DELETE, OPTIONS"),
                ("Access-Control-Allow-Headers","Authorization, Content-Type")])
        if method=="OPTIONS":
            status,data,content_type=204,b"","text/plain"
        elif path.startswith("/api/") or path=="/health":
            length=int(env.get("CONTENT_LENGTH") or "0")
            if not 0<=length<=100_000:
                status,data,content_type=413,b'{"detail":"Request too large"}',"application/json"
            else:
                status,data,content_type=respond(service,method,path,env["QUERY_STRING"],
                    env["wsgi.input"].read(length),env.get("HTTP_AUTHORIZATION",""),env.get("REMOTE_ADDR",""))
            headers.append(("Cache-Control","no-store"))
        else:
            dist=(ROOT/"frontend"/"dist").resolve()
            file=(dist/path.lstrip("/")).resolve()
            if dist not in file.parents or not file.is_file():
                file=dist/"index.html"
            import mimetypes
            if file.is_file():
                status,data,content_type=200,file.read_bytes(),mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            else:
                status,data,content_type=404,b"Build the frontend first or use the Vite dev server.","text/plain"
        start_response(f"{status} {HTTPStatus(status).phrase}",headers+[("Content-Type",content_type),("Content-Length",str(len(data)))])
        return [data]
    return app

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    with make_server("127.0.0.1",int(os.getenv("PORT","8000")),application(Service()),LocalServer,QuietHandler) as server:
        print("VolunteerRoute: http://127.0.0.1:"+str(server.server_port),flush=True)
        server.serve_forever()
