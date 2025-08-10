#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证工具类

提供各种数据验证功能。
"""

import re
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, date
from loguru import logger

class Validators:
    """验证器类
    
    提供各种数据验证方法。
    """
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """验证邮箱格式
        
        Args:
            email (str): 邮箱地址
            
        Returns:
            bool: 是否有效
        """
        if not email or not isinstance(email, str):
            return False
        
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email.strip()))
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """验证手机号格式
        
        Args:
            phone (str): 手机号码
            
        Returns:
            bool: 是否有效
        """
        if not phone or not isinstance(phone, str):
            return False
        
        # 中国大陆手机号格式
        pattern = r'^1[3-9][0-9]{9}$'
        return bool(re.match(pattern, phone.strip()))
    
    @staticmethod
    def validate_date(date_str: str) -> bool:
        """验证日期格式
        
        Args:
            date_str (str): 日期字符串
            
        Returns:
            bool: 是否有效
        """
        if not date_str or not isinstance(date_str, str):
            return False
        
        # 支持的日期格式
        date_formats = [
            '%Y-%m-%d',
            '%Y/%m/%d',
            '%Y年%m月%d日',
            '%Y-%m-%d %H:%M:%S',
            '%Y/%m/%d %H:%M:%S'
        ]
        
        for fmt in date_formats:
            try:
                datetime.strptime(date_str.strip(), fmt)
                return True
            except ValueError:
                continue
        
        return False
    
    @staticmethod
    def validate_salary(salary: Union[str, int, float]) -> bool:
        """验证薪资格式
        
        Args:
            salary (Union[str, int, float]): 薪资
            
        Returns:
            bool: 是否有效
        """
        if salary is None:
            return False
        
        if isinstance(salary, (int, float)):
            return salary > 0
        
        if isinstance(salary, str):
            # 移除常见的薪资单位和符号
            cleaned = re.sub(r'[kK万千元/月年\s]', '', salary.strip())
            
            # 检查是否为数字或数字范围
            if re.match(r'^[0-9]+(?:\.[0-9]+)?(?:-[0-9]+(?:\.[0-9]+)?)?$', cleaned):
                return True
        
        return False
    
    @staticmethod
    def validate_feishu_user_id(user_id: str) -> bool:
        """验证飞书用户ID格式
        
        Args:
            user_id (str): 飞书用户ID
            
        Returns:
            bool: 是否有效
        """
        if not user_id or not isinstance(user_id, str):
            return False
        
        # 飞书用户ID通常是字母数字组合
        pattern = r'^[a-zA-Z0-9_-]+$'
        return bool(re.match(pattern, user_id.strip())) and len(user_id.strip()) > 5
    
    @staticmethod
    def validate_feishu_app_token(app_token: str) -> bool:
        """验证飞书应用令牌格式
        
        Args:
            app_token (str): 飞书应用令牌
            
        Returns:
            bool: 是否有效
        """
        if not app_token or not isinstance(app_token, str):
            return False
        
        # 飞书应用令牌通常以特定前缀开头
        return app_token.strip().startswith(('cli_', 'app_')) and len(app_token.strip()) > 10
    
    @staticmethod
    def validate_bitable_app_token(app_token: str) -> bool:
        """验证多维表格应用令牌格式
        
        Args:
            app_token (str): 多维表格应用令牌
            
        Returns:
            bool: 是否有效
        """
        if not app_token or not isinstance(app_token, str):
            return False
        
        # 多维表格应用令牌格式
        pattern = r'^[a-zA-Z0-9_-]+$'
        return bool(re.match(pattern, app_token.strip())) and len(app_token.strip()) > 10
    
    @staticmethod
    def validate_bitable_table_id(table_id: str) -> bool:
        """验证多维表格表ID格式
        
        Args:
            table_id (str): 表ID
            
        Returns:
            bool: 是否有效
        """
        if not table_id or not isinstance(table_id, str):
            return False
        
        # 表ID格式
        pattern = r'^[a-zA-Z0-9_-]+$'
        return bool(re.match(pattern, table_id.strip())) and len(table_id.strip()) > 5
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """验证URL格式
        
        Args:
            url (str): URL地址
            
        Returns:
            bool: 是否有效
        """
        if not url or not isinstance(url, str):
            return False
        
        pattern = r'^https?://[^\s/$.?#].[^\s]*$'
        return bool(re.match(pattern, url.strip()))
    
    @staticmethod
    def validate_webhook_token(token: str) -> bool:
        """验证Webhook令牌格式
        
        Args:
            token (str): Webhook令牌
            
        Returns:
            bool: 是否有效
        """
        if not token or not isinstance(token, str):
            return False
        
        # Webhook令牌通常是随机字符串
        return len(token.strip()) >= 16
    
    @staticmethod
    def validate_candidate_data(data: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证面试者数据
        
        Args:
            data (Dict[str, Any]): 面试者数据
            
        Returns:
            Dict[str, List[str]]: 验证错误信息
        """
        errors = {}
        
        # 必填字段验证
        required_fields = ['name', 'email', 'position']
        for field in required_fields:
            if not data.get(field):
                if field not in errors:
                    errors[field] = []
                errors[field].append(f"{field}是必填字段")
        
        # 邮箱格式验证
        if data.get('email') and not Validators.validate_email(data['email']):
            if 'email' not in errors:
                errors['email'] = []
            errors['email'].append("邮箱格式不正确")
        
        # 手机号格式验证
        if data.get('phone') and not Validators.validate_phone(data['phone']):
            if 'phone' not in errors:
                errors['phone'] = []
            errors['phone'].append("手机号格式不正确")
        
        # 期望薪资验证
        if data.get('expected_salary') and not Validators.validate_salary(data['expected_salary']):
            if 'expected_salary' not in errors:
                errors['expected_salary'] = []
            errors['expected_salary'].append("期望薪资格式不正确")
        
        # 到岗时间验证
        if data.get('earliest_start_date') and not Validators.validate_date(data['earliest_start_date']):
            if 'earliest_start_date' not in errors:
                errors['earliest_start_date'] = []
            errors['earliest_start_date'].append("到岗时间格式不正确")
        
        # 工作年限验证
        if data.get('work_experience') is not None:
            try:
                exp = int(data['work_experience'])
                if exp < 0 or exp > 50:
                    if 'work_experience' not in errors:
                        errors['work_experience'] = []
                    errors['work_experience'].append("工作年限应在0-50年之间")
            except (ValueError, TypeError):
                if 'work_experience' not in errors:
                    errors['work_experience'] = []
                errors['work_experience'].append("工作年限应为数字")
        
        return errors
    
    @staticmethod
    def validate_interview_data(data: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证面试数据
        
        Args:
            data (Dict[str, Any]): 面试数据
            
        Returns:
            Dict[str, List[str]]: 验证错误信息
        """
        errors = {}
        
        # 必填字段验证
        required_fields = ['candidate_id', 'interviewer_id', 'scheduled_time']
        for field in required_fields:
            if not data.get(field):
                if field not in errors:
                    errors[field] = []
                errors[field].append(f"{field}是必填字段")
        
        # 面试时间验证
        if data.get('scheduled_time'):
            if isinstance(data['scheduled_time'], str):
                if not Validators.validate_date(data['scheduled_time']):
                    if 'scheduled_time' not in errors:
                        errors['scheduled_time'] = []
                    errors['scheduled_time'].append("面试时间格式不正确")
            elif isinstance(data['scheduled_time'], datetime):
                # 检查面试时间是否在未来
                if data['scheduled_time'] <= datetime.now():
                    if 'scheduled_time' not in errors:
                        errors['scheduled_time'] = []
                    errors['scheduled_time'].append("面试时间应在未来")
        
        # 面试官ID验证
        if data.get('interviewer_id') and not Validators.validate_feishu_user_id(data['interviewer_id']):
            if 'interviewer_id' not in errors:
                errors['interviewer_id'] = []
            errors['interviewer_id'].append("面试官ID格式不正确")
        
        # 面试状态验证
        valid_statuses = ['scheduled', 'in_progress', 'completed', 'cancelled', 'rescheduled']
        if data.get('status') and data['status'] not in valid_statuses:
            if 'status' not in errors:
                errors['status'] = []
            errors['status'].append(f"面试状态应为: {', '.join(valid_statuses)}")
        
        return errors
    
    @staticmethod
    def validate_config(config: Dict[str, Any]) -> Dict[str, List[str]]:
        """验证配置数据
        
        Args:
            config (Dict[str, Any]): 配置数据
            
        Returns:
            Dict[str, List[str]]: 验证错误信息
        """
        errors = {}
        
        # 飞书配置验证
        feishu_config = config.get('feishu', {})
        if feishu_config:
            if not feishu_config.get('app_id'):
                if 'feishu' not in errors:
                    errors['feishu'] = []
                errors['feishu'].append("飞书应用ID不能为空")
            
            if not feishu_config.get('app_secret'):
                if 'feishu' not in errors:
                    errors['feishu'] = []
                errors['feishu'].append("飞书应用密钥不能为空")
        
        # 多维表格配置验证
        bitable_config = config.get('bitable', {})
        if bitable_config:
            app_token = bitable_config.get('app_token')
            if app_token and not Validators.validate_bitable_app_token(app_token):
                if 'bitable' not in errors:
                    errors['bitable'] = []
                errors['bitable'].append("多维表格应用令牌格式不正确")
            
            table_id = bitable_config.get('table_id')
            if table_id and not Validators.validate_bitable_table_id(table_id):
                if 'bitable' not in errors:
                    errors['bitable'] = []
                errors['bitable'].append("多维表格表ID格式不正确")
        
        # 邮件配置验证
        email_config = config.get('email', {})
        if email_config:
            smtp_config = email_config.get('smtp', {})
            if smtp_config:
                if not smtp_config.get('host'):
                    if 'email' not in errors:
                        errors['email'] = []
                    errors['email'].append("SMTP主机不能为空")
                
                if not smtp_config.get('username') or not Validators.validate_email(smtp_config['username']):
                    if 'email' not in errors:
                        errors['email'] = []
                    errors['email'].append("SMTP用户名应为有效邮箱")
        
        return errors
    
    @staticmethod
    def sanitize_input(data: Any) -> Any:
        """清理输入数据
        
        Args:
            data (Any): 输入数据
            
        Returns:
            Any: 清理后的数据
        """
        if isinstance(data, str):
            # 移除危险字符
            data = re.sub(r'[<>"\'\\\/]', '', data)
            # 移除多余空白
            data = re.sub(r'\s+', ' ', data).strip()
            return data
        elif isinstance(data, dict):
            return {key: Validators.sanitize_input(value) for key, value in data.items()}
        elif isinstance(data, list):
            return [Validators.sanitize_input(item) for item in data]
        else:
            return data
    
    @staticmethod
    def is_valid_json(json_str: str) -> bool:
        """验证JSON格式
        
        Args:
            json_str (str): JSON字符串
            
        Returns:
            bool: 是否有效
        """
        if not json_str or not isinstance(json_str, str):
            return False
        
        try:
            import json
            json.loads(json_str)
            return True
        except (json.JSONDecodeError, ValueError):
            return False
    
    @staticmethod
    def validate_pagination(page: int, page_size: int, max_page_size: int = 100) -> Dict[str, str]:
        """验证分页参数
        
        Args:
            page (int): 页码
            page_size (int): 页面大小
            max_page_size (int): 最大页面大小
            
        Returns:
            Dict[str, str]: 验证错误信息
        """
        errors = {}
        
        if page < 1:
            errors['page'] = "页码应大于0"
        
        if page_size < 1:
            errors['page_size'] = "页面大小应大于0"
        elif page_size > max_page_size:
            errors['page_size'] = f"页面大小不能超过{max_page_size}"
        
        return errors