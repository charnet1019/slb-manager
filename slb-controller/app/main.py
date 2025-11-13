from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1 import clusters, slb, health
from app.core.config import settings

app = FastAPI(title=settings.PROJECT_NAME)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加路由
app.include_router(clusters.router, prefix=settings.API_V1_STR)
app.include_router(slb.router, prefix=settings.API_V1_STR)
app.include_router(health.router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {"message": "SLB Manager API"}

def main():
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    main()