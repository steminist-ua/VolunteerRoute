import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir:"./tests",testMatch:"**/*.spec.ts",workers:1,retries:0,
  use:{baseURL:"http://127.0.0.1:8000",trace:"retain-on-failure"},
  webServer:{
    command:"python3 tests/start_test_server.py",url:"http://127.0.0.1:8000/health",
    reuseExistingServer:false,timeout:25000,
  },
});
