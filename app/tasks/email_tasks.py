#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
邮件相关后台任务

处理邮件发送、接收和解析的异步任务。
"""

from celery import Celery
from typing import Dict, Any, Optional
from loguru import logger
from datetime import datetime

from app.config import Config
from app.models import Candidate, db
from app.services import EmailService, BitableService, FeishuService
from app.utils import EmailParser, TextExtractor

# 初始化Celery
celery = Celery('feishu_hr_bot')
celery.config_from_object(Config)

@celery.task(bind=True, max_retries=3)
def send_interview_email_task(self, candidate_id: int, template_type: str = 'interview_invitation') -> Dict[str, Any]:
    """发送面试邮件任务
    
    Args:
        candidate_id (int): 面试者ID
        template_type (str): 邮件模板类型
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始发送面试邮件，面试者ID: {candidate_id}")
        
        # 获取面试者信息
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            raise ValueError(f"未找到面试者，ID: {candidate_id}")
        
        # 检查邮件是否已发送
        if candidate.email_sent:
            logger.warning(f"面试者 {candidate.name} 的邮件已发送，跳过")
            return {
                'success': True,
                'message': '邮件已发送',
                'candidate_id': candidate_id
            }
        
        # 初始化邮件服务
        email_service = EmailService()
        
        # 发送邮件
        result = email_service.send_interview_invitation(
            candidate_email=candidate.email,
            candidate_name=candidate.name,
            position=candidate.position,
            template_type=template_type
        )
        
        if result['success']:
            # 更新面试者状态
            candidate.mark_email_sent()
            candidate.status = 'email_sent'
            candidate.email_sent_at = datetime.now()
            db.session.commit()
            
            logger.info(f"面试邮件发送成功，面试者: {candidate.name}")
            
            return {
                'success': True,
                'message': '邮件发送成功',
                'candidate_id': candidate_id,
                'email': candidate.email
            }
        else:
            raise Exception(f"邮件发送失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"发送面试邮件异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"邮件发送失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        # 更新面试者状态为发送失败
        try:
            candidate = Candidate.query.get(candidate_id)
            if candidate:
                candidate.status = 'email_failed'
                db.session.commit()
        except Exception as db_error:
            logger.error(f"更新面试者状态失败: {db_error}")
        
        return {
            'success': False,
            'error': str(e),
            'candidate_id': candidate_id
        }

@celery.task(bind=True)
def check_email_replies_task(self) -> Dict[str, Any]:
    """检查邮件回复任务
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始检查邮件回复")
        
        # 初始化邮件服务
        email_service = EmailService()
        
        # 检查新邮件
        new_emails = email_service.check_new_emails()
        
        processed_count = 0
        for email_data in new_emails:
            try:
                # 异步处理每封邮件
                process_email_reply_task.delay(email_data)
                processed_count += 1
            except Exception as e:
                logger.error(f"处理邮件异常: {e}")
                continue
        
        logger.info(f"邮件检查完成，发现 {len(new_emails)} 封新邮件，已提交 {processed_count} 个处理任务")
        
        return {
            'success': True,
            'total_emails': len(new_emails),
            'processed_emails': processed_count
        }
        
    except Exception as e:
        logger.error(f"检查邮件回复异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task(bind=True, max_retries=2)
def process_email_reply_task(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
    """处理邮件回复任务
    
    Args:
        email_data (Dict[str, Any]): 邮件数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始处理邮件回复，主题: {email_data.get('subject', 'N/A')}")
        
        # 初始化服务
        email_parser = EmailParser()
        text_extractor = TextExtractor()
        bitable_service = BitableService()
        feishu_service = FeishuService()
        
        # 检查是否为面试回复邮件
        subject = email_data.get('subject', '')
        content = email_data.get('content', '')
        sender_email = email_data.get('from', '')
        
        if not email_parser.is_interview_reply(subject, content):
            logger.info(f"邮件不是面试回复，跳过处理: {subject}")
            return {
                'success': True,
                'message': '非面试回复邮件',
                'subject': subject
            }
        
        # 从主题提取面试者姓名
        candidate_name = email_parser.extract_candidate_name_from_subject(subject)
        
        # 查找对应的面试者
        candidate = None
        if candidate_name:
            candidate = Candidate.query.filter_by(name=candidate_name).first()
        
        if not candidate:
            # 尝试通过邮箱查找
            candidate = Candidate.query.filter_by(email=sender_email).first()
        
        if not candidate:
            logger.warning(f"未找到对应的面试者，邮箱: {sender_email}, 姓名: {candidate_name}")
            return {
                'success': False,
                'error': '未找到对应的面试者',
                'email': sender_email,
                'name': candidate_name
            }
        
        # 解析邮件内容
        parsed_info = email_parser.parse_candidate_reply(content)
        
        # 使用AI增强提取（如果配置了OpenAI）
        if Config.OPENAI_API_KEY:
            ai_info = text_extractor.extract_candidate_info(content, use_ai=True)
            # 合并AI提取的信息
            for key, value in ai_info.items():
                if value and (key not in parsed_info or not parsed_info[key]):
                    parsed_info[key] = value
        
        # 更新面试者信息
        if parsed_info:
            candidate.update_from_email_reply(parsed_info)
            candidate.status = 'replied'
            candidate.email_replied_at = datetime.now()
            db.session.commit()
            
            logger.info(f"面试者信息更新成功: {candidate.name}")
            
            # 同步到多维表格
            try:
                bitable_service.update_candidate_reply_info(
                    candidate.feishu_record_id,
                    parsed_info
                )
                logger.info(f"多维表格同步成功: {candidate.name}")
            except Exception as e:
                logger.error(f"多维表格同步失败: {e}")
            
            # 发送通知给面试官
            try:
                send_interview_notification_task.delay(
                    candidate.id,
                    'candidate_replied'
                )
                logger.info(f"面试官通知已发送: {candidate.name}")
            except Exception as e:
                logger.error(f"发送面试官通知失败: {e}")
        
        return {
            'success': True,
            'candidate_id': candidate.id,
            'candidate_name': candidate.name,
            'extracted_fields': list(parsed_info.keys()) if parsed_info else []
        }
        
    except Exception as e:
        logger.error(f"处理邮件回复异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"邮件处理失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'email_data': email_data
        }

@celery.task
def batch_send_interview_emails_task(candidate_ids: list, template_type: str = 'interview_invitation') -> Dict[str, Any]:
    """批量发送面试邮件任务
    
    Args:
        candidate_ids (list): 面试者ID列表
        template_type (str): 邮件模板类型
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始批量发送面试邮件，共 {len(candidate_ids)} 个面试者")
        
        success_count = 0
        failed_count = 0
        
        for candidate_id in candidate_ids:
            try:
                # 异步发送每封邮件
                send_interview_email_task.delay(candidate_id, template_type)
                success_count += 1
            except Exception as e:
                logger.error(f"提交邮件发送任务失败，面试者ID: {candidate_id}, 错误: {e}")
                failed_count += 1
        
        logger.info(f"批量邮件发送任务提交完成，成功: {success_count}, 失败: {failed_count}")
        
        return {
            'success': True,
            'total': len(candidate_ids),
            'success_count': success_count,
            'failed_count': failed_count
        }
        
    except Exception as e:
        logger.error(f"批量发送面试邮件异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def cleanup_old_emails_task(days: int = 30) -> Dict[str, Any]:
    """清理旧邮件任务
    
    Args:
        days (int): 保留天数
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始清理 {days} 天前的邮件")
        
        # 初始化邮件服务
        email_service = EmailService()
        
        # 清理旧邮件
        result = email_service.cleanup_old_emails(days)
        
        logger.info(f"邮件清理完成，删除 {result.get('deleted_count', 0)} 封邮件")
        
        return {
            'success': True,
            'deleted_count': result.get('deleted_count', 0),
            'days': days
        }
        
    except Exception as e:
        logger.error(f"清理旧邮件异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

# 导入通知任务（避免循环导入）
from .notification_tasks import send_interview_notification_task