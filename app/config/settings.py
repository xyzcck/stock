"""
集中配置管理
支持从环境变量和配置文件读取配置
"""
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass

# 项目根目录
BASE_DIR = Path(__file__).parent.parent.parent

@dataclass
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    database: str
    charset: str = 'utf8mb4'
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 3600
    
    @property
    def url(self) -> str:
        return f"mysql+pymysql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}?charset={self.charset}"
    
    @property
    def dict_config(self) -> Dict[str, Any]:
        return {
            'host': self.host,
            'port': self.port,
            'user': self.user,
            'password': self.password,
            'database': self.database,
            'charset': self.charset
        }

@dataclass
class APIConfig:
    eastmoney_base_url: str = 'https://push2.eastmoney.com/api'
    request_timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    page_size: int = 100
    
@dataclass
class AppConfig:
    debug: bool = False
    secret_key: str = 'your-secret-key-change-in-production'
    data_dir: Path = BASE_DIR / 'data'
    log_level: str = 'INFO'
    
class ConfigManager:
    """配置管理器 - 单例模式"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._load_config()
    
    def _load_config(self):
        """加载配置 - 优先从环境变量读取"""
        # 数据库配置
        self.database = DatabaseConfig(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', '3306')),
            user=os.getenv('DB_USER', 'root'),
            password=os.getenv('DB_PASSWORD', ''),
            database=os.getenv('DB_NAME', 'stock'),
            pool_size=int(os.getenv('DB_POOL_SIZE', '10')),
            max_overflow=int(os.getenv('DB_MAX_OVERFLOW', '20'))
        )
        
        # API 配置
        self.api = APIConfig(
            eastmoney_base_url=os.getenv('EASTMONEY_URL', 'https://push2.eastmoney.com/api'),
            request_timeout=int(os.getenv('API_TIMEOUT', '30')),
            max_retries=int(os.getenv('API_MAX_RETRIES', '3')),
            page_size=int(os.getenv('API_PAGE_SIZE', '100'))
        )
        
        # 应用配置
        self.app = AppConfig(
            debug=os.getenv('APP_DEBUG', 'false').lower() == 'true',
            secret_key=os.getenv('SECRET_KEY', 'your-secret-key-change-in-production'),
            log_level=os.getenv('LOG_LEVEL', 'INFO')
        )
        
        # 设置数据目录
        data_dir = os.getenv('DATA_DIR', str(BASE_DIR / 'data'))
        self.app.data_dir = Path(data_dir)
        self.app.data_dir.mkdir(parents=True, exist_ok=True)
    
    def get_stockinfo_table_name(self, date: str) -> str:
        """根据日期生成 stockinfo 表名"""
        return f"stockinfo{date[:6]}"
    
    def reload(self):
        """重新加载配置"""
        self._load_config()

# 全局配置实例
config = ConfigManager()

# 兼容旧版配置
DATABASES = {
    'stock': config.database.dict_config
}
