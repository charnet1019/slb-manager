---
trigger: always_on
alwaysApply: true
---

# 一、项目基础信息
- 项目名称：slb-manager，下面包含slb-controller，slb-agent模块
- 技术栈：
  - 核心组件: keepalived-api，pyroute2, python3-etcd3
  - 框架：FastAPI
  - ORM：不使用（仅用 etcd）
  - 数据库：不使用（etcd 兼任）
  - 依赖管理：Poetry
  - 测试：pytest + httpx
  - 日志：structlog
  - 安全：JWT + CORS（可选）
- 部署方式：Docker + LXC（运行在任意 Proxmox 节点）


## 架构图解析
Controller
  ↓ (HTTP/gRPC)
etcd
  ↓ (Watch via etcd client)
Agent N


** 典型的 “控制平面 + 数据平面 + 配置中心” 模式，结构如下：
层级	      组件	                        职责
控制平面	Controller (FastAPI)	接收用户请求，生成配置，写入 etcd
配置中心	etcd	                存储期望状态（Desired State），支持 Watch
数据平面	Agent	                订阅 etcd 变更，校验并应用本地配置


# 二、项目目录结构（精简版）
slb-controller/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── clusters.py         # 多集群接口
│   │       ├── slb.py              # SLB 配置 CRUD
│   │       └── health.py           # 健康检查
│   ├── core/
│   │   ├── config.py               # Settings, etcd client
│   │   ├── security.py             # JWT（可选）
│   │   └── exceptions.py           # 自定义异常
│   ├── services/
│   │   ├── cluster_service.py      # 集群管理
│   │   └── slb_service.py          # SLB 业务逻辑
│   ├── utils/
│   │   ├── etcd_utils.py           # etcd 操作封装
│   │   └── keepalived_validator.py # 校验配置语法
│   └── main.py                     # FastAPI 入口
├── tests/
│   ├── conftest.py
│   └── test_clusters.py
├── pyproject.toml
├── .env.example
├── .env
├── Dockerfile
└── README.md


# 三、核心规范细则
## 1. 依赖管理（Poetry）

```toml
[tool.poetry.dependencies]
python = "^3.10"
fastapi = "^0.110"
uvicorn = "^0.29"
etcd3 = "^0.12"
keepalived-api = "^0.1.0"
pyroute2 = "^0.5.12"
httpx = "^0.27"
python-jose = "^3.3"
passlib = "^1.7"
```

## 2. etcd 存储结构（关键）

```python
# app/core/config.py
ETCD_PREFIX = "/cluster"

# 示例路径
CLUSTER_NODES = f"{ETCD_PREFIX}/{{cluster_name}}/nodes"
CLUSTER_RS = f"{ETCD_PREFIX}/{{cluster_name}}/rs"
CLUSTER_CONFIG = f"{ETCD_PREFIX}/{{cluster_name}}/config"
CLUSTER_VERSIONS = f"{ETCD_PREFIX}/{{cluster_name}}/versions"
```

## 3. Pydantic Schema（分层配置）

```python
# app/schemas/slb.py
from pydantic import BaseModel, Field
from typing import List, Dict
from ipaddress import IPv4Address

class GlobalConfig(BaseModel):
    vip: IPv4Address
    port: int
    protocol: str = "tcp"

class VRRPConfig(BaseModel):
    priority: int = 100
    advert_int: int = 1
    authentication: str = "pass"

class RealServer(BaseModel):
    ip: IPv4Address
    port: int
    weight: int = 1

class HealthCheck(BaseModel):
    type: str = "tcp"
    timeout: int = 3
    interval: int = 5

class SLBConfig(BaseModel):
    global_: GlobalConfig
    vrrp: VRRPConfig
    rs: List[RealServer]
    health_check: HealthCheck
```
** 使用 global_ 避免与 Python 关键字冲突  

## 4. API 接口设计（RESTful + CamelCase）

```python
# app/api/v1/clusters.py
@router.get("/clusters")
def list_clusters(service: ClusterService = Depends()):
    return service.list_clusters()

@router.post("/clusters/{cluster_name}")
def create_cluster(cluster_name: str, service: ClusterService = Depends()):
    return service.create_cluster(cluster_name)

@router.get("/clusters/{cluster_name}/nodes")
def get_nodes(cluster_name: str, service: ClusterService = Depends()):
    return service.get_nodes(cluster_name)

@router.get("/clusters/{cluster_name}/rs")
def get_rs(cluster_name: str, service: ClusterService = Depends()):
    return service.get_rs(cluster_name)

@router.post("/clusters/{cluster_name}/slb")
def create_slb(cluster_name: str, slb_config: SLBConfig, service: SLBService = Depends()):
    return service.create_slb(cluster_name, slb_config)
```

## 5. 服务层实现（核心逻辑）

```python
# app/services/cluster_service.py
from etcd3 import client as EtcdClient

class ClusterService:
    def __init__(self, etcd_client: EtcdClient):
        self.etcd = etcd_client

    def list_clusters(self):
        keys = self.etcd.get_prefix("/cluster")
        return [k.decode().split("/")[-1] for k in keys]

    def create_cluster(self, name: str):
        if self.etcd.get(f"/cluster/{name}"):
            raise ValueError("Cluster already exists")
        self.etcd.put(f"/cluster/{name}", "")
        return {"name": name, "status": "created"}

    def get_nodes(self, cluster_name: str):
        nodes = self.etcd.get_prefix(f"/cluster/{cluster_name}/nodes")
        return {k.decode().split("/")[-1]: v.decode() for k, v in nodes}

    def get_rs(self, cluster_name: str):
        rs = self.etcd.get_prefix(f"/cluster/{cluster_name}/rs")
        return [k.decode() for k in rs]
```

```python
# app/services/slb_service.py
import json
from datetime import datetime

class SLBService:
    def __init__(self, etcd_client: EtcdClient):
        self.etcd = etcd_client

    def create_slb(self, cluster_name: str, config: SLBConfig):
        # 1. 生成 keepalived 配置
        conf_str = self._render_keepalived(config)

        # 2. 校验语法
        if not validate_keepalived_config(conf_str):
            raise ValueError("Invalid keepalived config")

        # 3. 写入当前配置
        current_key = f"/cluster/{cluster_name}/config/current"
        self.etcd.put(current_key, json.dumps(config.dict()))

        # 4. 保存版本（最多20个）
        self._save_version(cluster_name, config)

        # 5. 触发 Agent（自动 watch）
        return {"message": "SLB created"}
```


```python
# app/utils/etcd_utils.py
def save_version(self, cluster_name: str, config: SLBConfig):
    versions_key = f"/cluster/{cluster_name}/versions"
    version_list = self.etcd.get(versions_key) or []

    # 保持最多20个
    if len(version_list) >= 20:
        oldest = version_list[0]
        self.etcd.delete(f"{versions_key}/{oldest}")

    version_id = str(datetime.now().timestamp())
    self.etcd.put(f"{versions_key}/{version_id}", json.dumps(config.dict()))
```

## 6. 版本回滚接口  

```python
@router.post("/clusters/{cluster_name}/rollback")
def rollback(cluster_name: str, version_id: str, service: SLBService = Depends()):
    version_key = f"/cluster/{cluster_name}/versions/{version_id}"
    config_str = service.etcd.get(version_key)
    if not config_str:
        raise HTTPException(404, "Version not found")

    config = SLBConfig(**json.loads(config_str))
    return service.create_slb(cluster_name, config)
```

## 7. Agent 侧行为（由你独立开发）
** Agent 仍监听 /cluster/<name>/config/current，并执行以下操作：  

- 获取配置
- 校验 keepalived.conf
- 应用到本地 keepalived
- 更新本地状态（如 VIP 是否 active）

# 代码风格
1. **命名规范**：
   - 类名：PascalCase（如`UserManager`）
   - 函数/方法：snake_case（如`get_user_by_id`）
   - 常量：UPPER_SNAKE_CASE（如`MAX_ATTEMPTS`）
2. **缩进**：4个空格，禁止使用Tab
3. **文件长度**：单文件不超过500行，复杂类拆分为多个模块
4. **注释**：所有公共方法必须有类型注解和docstring，使用英文注释

## API开发规范
### 接口设计
1. **RESTful规范**：
   - 资源路径：`/api/v1/users/{id}`
   - HTTP方法：GET/POST/PUT/PATCH/DELETE
   - 响应格式：JSON（使用CamelCase字段名）

2. **FastAPI示例**：
   ```python
   from fastapi import APIRouter, Depends, HTTPException
   from pydantic import BaseModel

   router = APIRouter()

   class UserCreate(BaseModel):
       email: str
       password: str

   @router.post("/users", status_code=201)
   def create_user(user: UserCreate, db: Session = Depends(get_db)):
       # 业务逻辑
       return {"message": "User created"}
   ```

### 错误处理
1. 统一使用HTTP状态码：
   - 400：客户端错误（参数校验失败）
   - 401：未认证
   - 403：权限不足
   - 404：资源不存在
   - 500：服务器内部错误

2. **全局异常捕获**（FastAPI）：
   ```python
   from fastapi import FastAPI, Request
   from fastapi.exceptions import RequestValidationError
   from starlette.exceptions import HTTPException as StarletteHTTPException

   app = FastAPI()

   @app.exception_handler(StarletteHTTPException)
   async def http_exception_handler(request, exc):
       return JSONResponse(
           status_code=exc.status_code,
           content={"detail": exc.detail}
       )
   ```

## 测试规范
### 单元测试
1. **pytest结构**：
   ```python
   # tests/test_users.py
   from django.urls import reverse
   import pytest

   @pytest.mark.django_db
   def test_user_creation(api_client):
       response = api_client.post(reverse('user-list'), data={'email': 'test@example.com'})
       assert response.status_code == 201
   ```

2. 覆盖率要求：核心模块≥80%，接口模块≥90%


## 安全规范
1. **输入校验**：
   - 所有用户输入必须通过Pydantic模型校验
   - 敏感字段（如密码）使用`SecretStr`类型
2. **XSS防护**

## 文档规范
1. 使用Sphinx或mkdocs生成文档
2. 所有公共API必须包含Swagger/OpenAPI文档
3. 重大变更需更新CHANGELOG.md
4. 已完成功能待完成功能写入README.md
