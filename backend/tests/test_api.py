from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from app.db import DB
from app.http import application
from app.service import FIXTURE, Service
from test_routing import P

class APITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=DB(str(Path(self.temp.name)/"test.sqlite3"))
        self.service=Service(self.db)
        self.wsgi=application(self.service)

    def call(self,method,path,body=None,token="",status=200,origin=""):
        url=urlsplit(path)
        data=json.dumps(body).encode() if body is not None else b""
        info=[]
        env={"REQUEST_METHOD":method,"PATH_INFO":url.path,"QUERY_STRING":url.query,"HTTP_ORIGIN":origin,
             "CONTENT_LENGTH":str(len(data)),"wsgi.input":BytesIO(data),"HTTP_AUTHORIZATION":"Bearer "+token,"REMOTE_ADDR":"localhost"}
        raw=b"".join(self.wsgi(env,lambda s,h:info.extend([s,dict(h)])))
        self.assertEqual(int(info[0].split()[0]),status,raw.decode())
        if origin:
            self.assertEqual(info[1].get("Access-Control-Allow-Origin"),origin)
        return json.loads(raw) if info[1]["Content-Type"].startswith("application/") else raw

    def register(self,email="user@example.test"):
        return self.call("POST","/api/v1/auth/register",{"email":email,"name":"Волонтер","password":"route-test-password"})

    def test_register_login_logout_profile_and_delete(self):
        acc=self.register()
        token=acc["token"]
        self.call("POST","/api/v1/auth/register",{"email":"user@example.test","name":"Користувач","password":"route-test-password"},status=409)
        with self.db.connect() as q:
            row=q("SELECT * FROM users").fetchone()
            self.assertNotEqual(row["password"],"route-test-password")
            self.assertNotEqual(q("SELECT token FROM sessions").fetchone()["token"],token)
        profile=self.call("PATCH","/api/v1/users/me",{"name":"Координатор","profile":"fast"},token)
        self.assertEqual(profile["profile"],"fast")
        self.call("POST","/api/v1/auth/logout",token=token)
        self.call("GET","/api/v1/users/me",token=token,status=401)
        acc=self.call("POST","/api/v1/auth/login",{"email":"user@example.test","password":"route-test-password"})
        token=acc["token"]
        self.call("DELETE","/api/v1/users/me",{"password":"bad"},token,status=403)
        self.call("DELETE","/api/v1/users/me",{"password":"route-test-password"},token)
        self.call("GET","/api/v1/users/me",token=token,status=401)

    def test_route_history_export_crud_and_isolation(self):
        token=self.register()["token"]
        other=self.register("test@example.test")["token"]
        data={"points":P,"weights":[25,40,25,10],"profile":"volunteer"}
        with patch.dict(os.environ,{"ROUTING_GRAPH":str(FIXTURE)}):
            result=self.call("POST","/api/v1/routes/calculate",data,token)
        calc=result["calculation_id"]
        self.call("GET","/api/v1/history/"+calc,token=other,status=404)
        self.call("POST","/api/v1/routes",{"title":"Чужий","calculation_id":calc},other,status=404)
        route=self.call("POST","/api/v1/routes",{"title":"Міський","calculation_id":calc,"selected":0},token)
        url="/api/v1/routes/"+route["id"]
        self.call("GET",url,token=other,status=404)
        self.call("DELETE",url,token=other,status=404)
        self.call("PATCH",url,{"title":"Дніпро"},token)
        self.assertEqual(self.call("GET","/api/v1/routes?q="+ "%D0%B4%D0%BD",token=token)["total"],1)
        self.call("POST",url+"/duplicate",token=token)
        self.assertEqual(self.call("GET",url+"/export?format=geojson",token=token)["type"],"FeatureCollection")
        self.assertTrue(self.call("GET",url+"/export?format=csv",token=token).startswith(b"\xef\xbb\xbf"))
        self.assertEqual(self.call("GET",url+"/export?format=json",token=token)["points"][1]["name"],"1")
        self.call("DELETE",url,token=token)
        self.assertEqual(self.call("GET","/api/v1/analytics?days=7",token=token)["count"],1)
        self.assertEqual(self.call("GET","/api/v1/analytics",token=other)["count"],0)
        template=self.call("POST","/api/v1/templates",{**data,"title":"Шаблон"},token)
        self.assertEqual(self.call("GET","/api/v1/templates/"+template["id"],token=token)["payload"]["points"][0]["name"],"А")
        self.call("GET","/api/v1/admin/overview",token=token,status=403)

    def test_guest_validation_cors_and_disabled_provider(self):
        self.assertEqual(self.call("GET","/health",origin="http://localhost:5173")["status"],"ok")
        self.call("POST","/api/v1/demo/calculate",{"points":P,"weights":[0]*4},status=422)
        self.assertTrue(self.call("POST","/api/v1/demo/calculate",{"points":P,"weights":[25]*4})["demo"])
        token=self.register()["token"]
        self.call("POST","/api/v1/routes/calculate",{"points":P*5,"weights":[25]*4},token,status=422)
        with patch.dict(os.environ,{"ROUTING_GRAPH":"","VALHALLA_URL":"","GEOCODER_URL":""}):
            self.call("POST","/api/v1/routes/calculate",{"points":P,"weights":[25]*4},token,status=503)
            self.call("GET","/api/v1/geocode/search?q=Dnipro",token=token,status=503)

    def test_address_lookup_and_account_recovery_with_stub(self):
        token=self.register()["token"]
        with patch.dict(os.environ,{"GEOCODER_URL":"https://geo.invalid","RESEND_API_KEY":"test","MAIL_FROM":"test@example.test","PUBLIC_WEB_URL":"https://example.test"}):
            with patch("app.service.cached_geocode",return_value=[{"lat":"48.45","lon":"35.05","display_name":"Дніпро, Україна"}]):
                result=self.call("GET","/api/v1/geocode/search?q=Dnipro",token=token)
            self.assertEqual(result[0]["name"],"Дніпро")
            with patch("app.service.fetch_json",return_value={"id":"sent"}) as call:
                self.call("POST","/api/v1/auth/recover",{"email":"user@example.test"})
            reset=call.call_args.args[1]["text"].split("token=")[1]
            body={"password":"replacement-password","token":reset}
            self.call("POST","/api/v1/auth/reset",body)
            self.call("POST","/api/v1/auth/reset",body,status=400)
            self.call("GET","/api/v1/users/me",token=token,status=401)
            self.call("POST","/api/v1/auth/login",{"email":"user@example.test","password":"replacement-password"})

    def test_admin_status_and_sanitized_error_events(self):
        owner=self.register()
        admin=self.register("admin@example.test")
        with self.db.connect() as q:
            q("UPDATE users SET role='admin' WHERE id=?",(admin["user"]["id"],))
        with patch.dict(os.environ,{"GEOCODER_URL":""}):
            self.call("GET","/api/v1/geocode/search?q=private-address",token=owner["token"],status=503)
        overview=self.call("GET","/api/v1/admin/overview",token=admin["token"])
        self.assertEqual(overview["events"][0]["event"],"provider_unavailable")
        self.assertNotIn("private-address",str(overview))
        path="/api/v1/admin/users/"+owner["user"]["id"]
        self.call("PATCH",path,{"status":"suspended"},admin["token"])
        self.call("GET","/api/v1/users/me",token=owner["token"],status=401)
        self.call("PATCH",path,{"status":"active"},admin["token"])
        self.call("POST","/api/v1/auth/login",{"email":"user@example.test","password":"route-test-password"})
