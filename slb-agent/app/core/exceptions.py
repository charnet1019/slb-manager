class SLBAgentError(Exception):
    """SLB Agent基础异常类"""
    pass

class ConfigValidationError(SLBAgentError):
    """配置验证异常"""
    pass

class KeepalivedError(SLBAgentError):
    """Keepalived操作异常"""
    pass

class EtcdConnectionError(SLBAgentError):
    """Etcd连接异常"""
    pass