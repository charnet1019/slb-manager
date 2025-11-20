from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api.v1 import clusters, slb, health, auth
from app.core.config import settings
from app.core.etcd_client import EtcdClientSingleton
import logging

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化 etcd 客户端
    logger.info("Initializing etcd client...")
    try:
        EtcdClientSingleton.get_client()
        logger.info("Etcd client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize etcd client: {e}")
        raise
    
    yield
    
    # 关闭时清理资源
    logger.info("Shutting down application...")
    EtcdClientSingleton.close()
    logger.info("Application shutdown complete")

app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加路由
app.include_router(auth.router, prefix=settings.API_V1_STR)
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