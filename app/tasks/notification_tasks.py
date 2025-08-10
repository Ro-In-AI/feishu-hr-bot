#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通知相关后台任务

处理飞书消息通知的异步任务。
"""

from celery import Celery
from typing import Dict, Any, Optional, List
from loguru import logger
from datetime import datetime, timedelta

from app.config import Config
from app.models import Candidate, Interview, db
from app.services import FeishuService

# 初始化Celery
celery = Celery('feishu_hr_bot')
celery.config_from_object(Config)

@celery.task(bind=True, max_retries=3)
def send_interview_notification_task(self, candidate_id: int, notification_type: str, additional_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """发送面试通知任务
    
    Args:
        candidate_id (int): 面试者ID
        notification_type (str): 通知类型
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始发送面试通知，面试者ID: {candidate_id}, 类型: {notification_type}")
        
        # 获取面试者信息
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            raise ValueError(f"未找到面试者，ID: {candidate_id}")
        
        # 检查是否有分配的面试官
        if not candidate.interviewer_id:
            logger.warning(f"面试者 {candidate.name} 未分配面试官，跳过通知")
            return {
                'success': True,
                'message': '未分配面试官，跳过通知',
                'candidate_id': candidate_id
            }
        
        # 初始化飞书服务
        feishu_service = FeishuService()
        
        # 根据通知类型发送不同的消息
        if notification_type == 'candidate_replied':
            result = _send_candidate_replied_notification(
                feishu_service, candidate, additional_data
            )
        elif notification_type == 'interview_scheduled':
            result = _send_interview_scheduled_notification(
                feishu_service, candidate, additional_data
            )
        elif notification_type == 'interview_reminder':
            result = _send_interview_reminder_notification(
                feishu_service, candidate, additional_data
            )
        elif notification_type == 'interview_completed':
            result = _send_interview_completed_notification(
                feishu_service, candidate, additional_data
            )
        else:
            raise ValueError(f"未知的通知类型: {notification_type}")
        
        if result['success']:
            logger.info(f"面试通知发送成功，面试者: {candidate.name}, 类型: {notification_type}")
            return {
                'success': True,
                'message': '通知发送成功',
                'candidate_id': candidate_id,
                'notification_type': notification_type
            }
        else:
            raise Exception(f"通知发送失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"发送面试通知异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"通知发送失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'candidate_id': candidate_id,
            'notification_type': notification_type
        }

@celery.task(bind=True, max_retries=2)
def send_reminder_notification_task(self, interview_id: int, reminder_type: str = 'before_interview') -> Dict[str, Any]:
    """发送提醒通知任务
    
    Args:
        interview_id (int): 面试ID
        reminder_type (str): 提醒类型
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始发送提醒通知，面试ID: {interview_id}, 类型: {reminder_type}")
        
        # 获取面试信息
        interview = Interview.query.get(interview_id)
        if not interview:
            raise ValueError(f"未找到面试，ID: {interview_id}")
        
        candidate = interview.candidate
        if not candidate:
            raise ValueError(f"面试关联的面试者不存在，面试ID: {interview_id}")
        
        # 初始化飞书服务
        feishu_service = FeishuService()
        
        # 发送提醒消息
        if reminder_type == 'before_interview':
            # 面试前提醒
            card_content = feishu_service.create_interview_reminder_card(
                candidate_name=candidate.name,
                position=candidate.position,
                interview_time=interview.scheduled_time,
                interview_location=interview.location or '线上面试',
                meeting_url=interview.meeting_url
            )
            
            result = feishu_service.send_card_message(
                user_id=interview.interviewer_id,
                card_content=card_content
            )
        elif reminder_type == 'interview_starting':
            # 面试即将开始提醒
            message = f"面试即将开始！\n\n" \
                     f"面试者：{candidate.name}\n" \
                     f"应聘岗位：{candidate.position}\n" \
                     f"面试时间：{interview.scheduled_time.strftime('%Y-%m-%d %H:%M')}\n" \
                     f"面试地点：{interview.location or '线上面试'}"
            
            if interview.meeting_url:
                message += f"\n会议链接：{interview.meeting_url}"
            
            result = feishu_service.send_text_message(
                user_id=interview.interviewer_id,
                message=message
            )
        else:
            raise ValueError(f"未知的提醒类型: {reminder_type}")
        
        if result['success']:
            logger.info(f"提醒通知发送成功，面试ID: {interview_id}, 类型: {reminder_type}")
            return {
                'success': True,
                'message': '提醒发送成功',
                'interview_id': interview_id,
                'reminder_type': reminder_type
            }
        else:
            raise Exception(f"提醒发送失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"发送提醒通知异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"提醒发送失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=15 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'interview_id': interview_id,
            'reminder_type': reminder_type
        }

@celery.task
def batch_send_notifications_task(candidate_ids: List[int], notification_type: str, additional_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """批量发送通知任务
    
    Args:
        candidate_ids (List[int]): 面试者ID列表
        notification_type (str): 通知类型
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始批量发送通知，共 {len(candidate_ids)} 个面试者，类型: {notification_type}")
        
        success_count = 0
        failed_count = 0
        
        for candidate_id in candidate_ids:
            try:
                # 异步发送每个通知
                send_interview_notification_task.delay(
                    candidate_id, notification_type, additional_data
                )
                success_count += 1
            except Exception as e:
                logger.error(f"提交通知任务失败，面试者ID: {candidate_id}, 错误: {e}")
                failed_count += 1
        
        logger.info(f"批量通知任务提交完成，成功: {success_count}, 失败: {failed_count}")
        
        return {
            'success': True,
            'total': len(candidate_ids),
            'success_count': success_count,
            'failed_count': failed_count,
            'notification_type': notification_type
        }
        
    except Exception as e:
        logger.error(f"批量发送通知异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def send_daily_summary_task() -> Dict[str, Any]:
    """发送每日汇总任务
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始发送每日汇总")
        
        # 获取今日数据统计
        today = datetime.now().date()
        
        # 今日新增面试者
        new_candidates = Candidate.query.filter(
            Candidate.created_at >= today
        ).count()
        
        # 今日邮件回复
        replied_candidates = Candidate.query.filter(
            Candidate.email_replied_at >= today
        ).count()
        
        # 今日面试安排
        scheduled_interviews = Interview.query.filter(
            Interview.created_at >= today
        ).count()
        
        # 今日完成面试
        completed_interviews = Interview.query.filter(
            Interview.updated_at >= today,
            Interview.status == 'completed'
        ).count()
        
        # 构建汇总消息
        summary_message = f"📊 每日HR机器人汇总 ({today.strftime('%Y-%m-%d')})\n\n" \
                         f"📝 新增面试者：{new_candidates} 人\n" \
                         f"📧 邮件回复：{replied_candidates} 人\n" \
                         f"📅 面试安排：{scheduled_interviews} 场\n" \
                         f"✅ 完成面试：{completed_interviews} 场"
        
        # 发送给管理员（如果配置了）
        if Config.ADMIN_USER_ID:
            feishu_service = FeishuService()
            result = feishu_service.send_text_message(
                user_id=Config.ADMIN_USER_ID,
                message=summary_message
            )
            
            if result['success']:
                logger.info("每日汇总发送成功")
                return {
                    'success': True,
                    'message': '每日汇总发送成功',
                    'stats': {
                        'new_candidates': new_candidates,
                        'replied_candidates': replied_candidates,
                        'scheduled_interviews': scheduled_interviews,
                        'completed_interviews': completed_interviews
                    }
                }
            else:
                raise Exception(f"汇总发送失败: {result.get('error', '未知错误')}")
        else:
            logger.info("未配置管理员用户ID，跳过每日汇总")
            return {
                'success': True,
                'message': '未配置管理员用户ID',
                'stats': {
                    'new_candidates': new_candidates,
                    'replied_candidates': replied_candidates,
                    'scheduled_interviews': scheduled_interviews,
                    'completed_interviews': completed_interviews
                }
            }
            
    except Exception as e:
        logger.error(f"发送每日汇总异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

def _send_candidate_replied_notification(feishu_service: FeishuService, candidate: Candidate, additional_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """发送面试者回复通知
    
    Args:
        feishu_service (FeishuService): 飞书服务实例
        candidate (Candidate): 面试者对象
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 发送结果
    """
    # 创建面试者信息卡片
    card_content = feishu_service.create_candidate_info_card(
        candidate_name=candidate.name,
        position=candidate.position,
        email=candidate.email,
        phone=candidate.phone,
        expected_salary=candidate.expected_salary,
        earliest_start_date=candidate.earliest_start_date,
        current_company=candidate.current_company,
        work_experience=candidate.work_experience,
        additional_info=candidate.additional_info
    )
    
    return feishu_service.send_card_message(
        user_id=candidate.interviewer_id,
        card_content=card_content
    )

def _send_interview_scheduled_notification(feishu_service: FeishuService, candidate: Candidate, additional_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """发送面试安排通知
    
    Args:
        feishu_service (FeishuService): 飞书服务实例
        candidate (Candidate): 面试者对象
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 发送结果
    """
    interview_data = additional_data or {}
    
    message = f"📅 面试已安排\n\n" \
             f"面试者：{candidate.name}\n" \
             f"应聘岗位：{candidate.position}\n" \
             f"面试时间：{interview_data.get('scheduled_time', 'N/A')}\n" \
             f"面试地点：{interview_data.get('location', 'N/A')}"
    
    if interview_data.get('meeting_url'):
        message += f"\n会议链接：{interview_data['meeting_url']}"
    
    return feishu_service.send_text_message(
        user_id=candidate.interviewer_id,
        message=message
    )

def _send_interview_reminder_notification(feishu_service: FeishuService, candidate: Candidate, additional_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """发送面试提醒通知
    
    Args:
        feishu_service (FeishuService): 飞书服务实例
        candidate (Candidate): 面试者对象
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 发送结果
    """
    reminder_data = additional_data or {}
    
    message = f"⏰ 面试提醒\n\n" \
             f"面试者：{candidate.name}\n" \
             f"应聘岗位：{candidate.position}\n" \
             f"面试时间：{reminder_data.get('scheduled_time', 'N/A')}\n" \
             f"提醒时间：{reminder_data.get('reminder_time', 'N/A')}"
    
    return feishu_service.send_text_message(
        user_id=candidate.interviewer_id,
        message=message
    )

def _send_interview_completed_notification(feishu_service: FeishuService, candidate: Candidate, additional_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """发送面试完成通知
    
    Args:
        feishu_service (FeishuService): 飞书服务实例
        candidate (Candidate): 面试者对象
        additional_data (Optional[Dict[str, Any]]): 额外数据
        
    Returns:
        Dict[str, Any]: 发送结果
    """
    completion_data = additional_data or {}
    
    message = f"✅ 面试已完成\n\n" \
             f"面试者：{candidate.name}\n" \
             f"应聘岗位：{candidate.position}\n" \
             f"面试结果：{completion_data.get('result', 'N/A')}\n" \
             f"完成时间：{completion_data.get('completed_time', 'N/A')}"
    
    return feishu_service.send_text_message(
        user_id=candidate.interviewer_id,
        message=message
    )