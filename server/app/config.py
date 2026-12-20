from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    
    database_url: str = "postgresql+asyncpg://gateway:gateway@localhost:5432/gateway"
    redis_url: str = "redis://localhost:6379/0"
    admin_api_key: str = "dev-admin-key"
    upstream_base_url: str = "http://localhost:9000"
    upstream_timeout_seconds: float = 10.0
    key_cache_ttl_seconds: int = 60
    fail_open: bool = True # if Redis is down: allow traffic (True) or return 503 (False)
    
    
settings = Settings()
