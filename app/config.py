#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用配置模块

包含了应用的所有配置项，支持从环境变量读取配置。
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """应用配置类"""
    
    # Flask基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # 数据库配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///hr_bot.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    # Redis配置
    REDIS_URL = os.environ.get('REDIS_URL') or 'redis://localhost:6379/0'
    
    # Celery配置
    CELERY_BROKER_URL = REDIS_URL
    CELERY_RESULT_BACKEND = REDIS_URL
    CELERY_TASK_SERIALIZER = 'json'
    CELERY_RESULT_SERIALIZER = 'json'
    CELERY_ACCEPT_CONTENT = ['json']
    CELERY_TIMEZONE = 'Asia/Shanghai'
    CELERY_ENABLE_UTC = True
    
    # 飞书配置
    FEISHU_APP_ID = os.environ.get('FEISHU_APP_ID')
    FEISHU_APP_SECRET = os.environ.get('FEISHU_APP_SECRET')
    FEISHU_VERIFICATION_TOKEN = os.environ.get('FEISHU_VERIFICATION_TOKEN')
    FEISHU_ENCRYPT_KEY = os.environ.get('FEISHU_ENCRYPT_KEY')
    
    # 多维表格配置
    FEISHU_BITABLE_APP_TOKEN = os.environ.get('FEISHU_BITABLE_APP_TOKEN')
    FEISHU_BITABLE_TABLE_ID = os.environ.get('FEISHU_BITABLE_TABLE_ID')
    
    # 邮件配置
    SMTP_SERVER = os.environ.get('SMTP_SERVER') or 'smtp.gmail.com'
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USE_TLS = os.environ.get('SMTP_USE_TLS', 'True').lower() == 'true'
    EMAIL_USERNAME = os.environ.get('EMAIL_USERNAME')
    EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD')
    
    # IMAP配置
    IMAP_SERVER = os.environ.get('IMAP_SERVER') or 'imap.gmail.com'
    IMAP_PORT = int(os.environ.get('IMAP_PORT', 993))
    IMAP_USE_SSL = os.environ.get('IMAP_USE_SSL', 'True').lower() == 'true'
    
    # OpenAI配置
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL') or 'gpt-3.5-turbo'
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = os.environ.get('LOG_FILE') or 'logs/hr_bot.log'
    
    # Webhook配置
    WEBHOOK_URL = os.environ.get('WEBHOOK_URL')
    
    # 邮件模板配置
    INTERVIEW_EMAIL_TEMPLATE_PATH = os.environ.get('INTERVIEW_EMAIL_TEMPLATE_PATH') or 'templates/interview_email.html'
    INTERVIEW_REMINDER_TEMPLATE_PATH = os.environ.get('INTERVIEW_REMINDER_TEMPLATE_PATH') or 'templates/interview_reminder.html'
    
    # 业务配置
    DEFAULT_INTERVIEW_DURATION = 60  # 默认面试时长（分钟）
    EMAIL_CHECK_INTERVAL = 300  # 邮件检查间隔（秒）
    MAX_RETRY_ATTEMPTS = 3  # 最大重试次数
    
    @staticmethod
    def validate_config():
        """验证必要的配置项
        
        Raises:
            ValueError: 当必要配置缺失时抛出异常
        """
        required_configs = [
            'FEISHU_APP_ID',
            'FEISHU_APP_SECRET',
            'FEISHU_BITABLE_APP_TOKEN',
            'EMAIL_USERNAME',
            'EMAIL_PASSWORD'
        ]
        
        missing_configs = []
        for config in required_configs:
            if not getattr(Config, config):
                missing_configs.append(config)
        
        if missing_configs:
            raise ValueError(f"缺少必要配置项: {', '.join(missing_configs)}")
    
    @classmethod
    def get_database_uri(cls):
        """获取数据库连接URI
        
        Returns:
            str: 数据库连接URI
        """
        return cls.SQLALCHEMY_DATABASE_URI
    
    @classmethod
    def is_development(cls):
        """判断是否为开发环境
        
        Returns:
            bool: 是否为开发环境
        """
        return os.environ.get('FLASK_ENV') == 'development'
    
    @classmethod
    def is_production(cls):
        """判断是否为生产环境
        
        Returns:
            bool: 是否为生产环境
        """
        return os.environ.get('FLASK_ENV') == 'production'

class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    SQLALCHEMY_ECHO = False

class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

# 配置字典
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}