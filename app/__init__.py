#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书HR机器人应用模块

这个模块包含了应用的核心功能，包括Flask应用工厂、数据库初始化、
蓝图注册等。
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from loguru import logger
import os

# 全局扩展实例
db = SQLAlchemy()
migrate = Migrate()

def create_app(config_name=None):
    """应用工厂函数
    
    Args:
        config_name (str, optional): 配置名称. Defaults to None.
        
    Returns:
        Flask: Flask应用实例
    """
    app = Flask(__name__)
    
    # 加载配置
    from app.config import Config
    app.config.from_object(Config)
    
    # 初始化扩展
    db.init_app(app)
    migrate.init_app(app, db)
    
    # 注册蓝图
    register_blueprints(app)
    
    # 注册错误处理器
    register_error_handlers(app)
    
    # 初始化后台任务
    init_celery(app)
    
    logger.info("Flask应用创建成功")
    
    return app

def register_blueprints(app):
    """注册蓝图
    
    Args:
        app (Flask): Flask应用实例
    """
    from app.controllers.webhook_controller import webhook_bp
    from app.controllers.bot_controller import bot_bp
    
    app.register_blueprint(webhook_bp, url_prefix='/webhook')
    app.register_blueprint(bot_bp, url_prefix='/bot')
    
    logger.info("蓝图注册完成")

def register_error_handlers(app):
    """注册错误处理器
    
    Args:
        app (Flask): Flask应用实例
    """
    @app.errorhandler(404)
    def not_found_error(error):
        return {'error': 'Not found'}, 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        logger.error(f"内部服务器错误: {error}")
        return {'error': 'Internal server error'}, 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        logger.error(f"未处理的异常: {e}")
        return {'error': 'An unexpected error occurred'}, 500

def init_celery(app):
    """初始化Celery
    
    Args:
        app (Flask): Flask应用实例
    """
    try:
        from app.tasks import make_celery
        celery = make_celery(app)
        logger.info("Celery初始化成功")
        return celery
    except Exception as e:
        logger.warning(f"Celery初始化失败: {e}")
        return None