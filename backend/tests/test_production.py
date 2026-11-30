import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.db import DB
from app.service import Error, Service

try:
    from fastapi.testclient import TestClient
except ImportError:
    TestClient=None

class ProductionAdapterTests(unittest.TestCase):
    @unittest.skipUnless(TestClient,"FastAPI TestClient not installed")
    def test_openapi_and_fastapi_permissions(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{"DATABASE_URL":str(Path(folder)/"api.db")}):
            from app.main import app
            client=TestClient(app)
            self.assertEqual(client.get("/health").status_code,200)
            schema=client.get("/openapi.json").json()
            self.assertIn("/api/v1/routes/{id}",schema["paths"])
            self.assertEqual(schema["paths"]["/api/v1/users/me"]["get"]["security"],[{"BearerAuth":[]}])
            self.assertEqual(client.get("/api/v1/users/me").status_code,401)
            self.assertEqual(client.post("/api/v1/demo/calculate",content=b" "*100001).status_code,413)

    @unittest.skipUnless(os.getenv("VR_POSTGRES_TEST_DSN"),"PostGIS integration database not configured")
    def test_postgis_storage(self):
        db=DB(os.environ["VR_POSTGRES_TEST_DSN"])
        service=Service(db)
        email=f"{uuid4()}@example.test"
        user=service.auth("register",{"email":email,"password":"Postgres-test-password","name":"QA"})
        with db.connect() as q:
            self.assertIn("3.",q("SELECT postgis_version() AS version").fetchone()["version"])
        self.assertEqual(service.get_user(user["token"])["email"],email)
        service.dispatch("DELETE","/api/v1/users/me",{},{"password":"Postgres-test-password"},user["token"],"test")
        with self.assertRaises(Error):
            service.get_user(user["token"])
