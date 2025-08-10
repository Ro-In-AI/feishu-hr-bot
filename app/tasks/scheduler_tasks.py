#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日程相关后台任务

处理面试日程安排、提醒等异步任务。
"""

from celery import Celery
from typing import Dict, Any, Optional, List
from loguru import logger
from datetime import datetime, timedelta

from app.config import Config
from app.models import Candidate, Interview, db
from app.services import SchedulerService, FeishuService
from app.tasks.notification_tasks import send_reminder_notification_task

# 初始化Celery
celery = Celery('feishu_hr_bot')
celery.config_from_object(Config)

@celery.task(bind=True, max_retries=3)
def create_interview_schedule_task(self, candidate_id: int, interview_data: Dict[str, Any]) -> Dict[str, Any]:
    """创建面试日程任务
    
    Args:
        candidate_id (int): 面试者ID
        interview_data (Dict[str, Any]): 面试数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始创建面试日程，面试者ID: {candidate_id}")
        
        # 获取面试者信息
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            raise ValueError(f"未找到面试者，ID: {candidate_id}")
        
        # 初始化日程服务
        scheduler_service = SchedulerService()
        
        # 创建面试记录
        interview = Interview.create_interview(
            candidate_id=candidate_id,
            interviewer_id=interview_data['interviewer_id'],
            scheduled_time=datetime.fromisoformat(interview_data['scheduled_time']),
            location=interview_data.get('location'),
            interview_type=interview_data.get('interview_type', 'technical'),
            notes=interview_data.get('notes')
        )
        
        # 创建飞书日历事件
        calendar_result = scheduler_service.create_interview_calendar_event(
            interview_id=interview.id,
            title=f"面试 - {candidate.name} ({candidate.position})",
            start_time=interview.scheduled_time,
            end_time=interview.scheduled_time + timedelta(hours=1),
            attendees=[interview.interviewer_id],
            location=interview.location,
            description=f"面试者：{candidate.name}\n应聘岗位：{candidate.position}\n联系方式：{candidate.email}"
        )
        
        if calendar_result['success']:
            # 更新面试记录的日历事件ID
            interview.calendar_event_id = calendar_result.get('event_id')
            
            # 创建面试文档（如果需要）
            if interview_data.get('create_document', True):
                doc_result = scheduler_service.create_interview_document(
                    interview_id=interview.id,
                    candidate_name=candidate.name,
                    position=candidate.position,
                    interviewer_id=interview.interviewer_id
                )
                
                if doc_result['success']:
                    interview.document_url = doc_result.get('document_url')
                    interview.document_id = doc_result.get('document_id')
            
            # 更新面试者状态
            candidate.status = 'interview_scheduled'
            interview.status = 'scheduled'
            
            db.session.commit()
            
            # 安排面试提醒
            _schedule_interview_reminders(interview.id)
            
            # 发送面试安排通知
            from app.tasks.notification_tasks import send_interview_notification_task
            send_interview_notification_task.delay(
                candidate_id,
                'interview_scheduled',
                {
                    'scheduled_time': interview.scheduled_time.strftime('%Y-%m-%d %H:%M'),
                    'location': interview.location,
                    'meeting_url': interview.meeting_url
                }
            )
            
            logger.info(f"面试日程创建成功，面试者: {candidate.name}")
            
            return {
                'success': True,
                'message': '面试日程创建成功',
                'interview_id': interview.id,
                'candidate_id': candidate_id,
                'calendar_event_id': interview.calendar_event_id,
                'document_url': interview.document_url
            }
        else:
            raise Exception(f"创建日历事件失败: {calendar_result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"创建面试日程异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"日程创建失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        # 更新面试者状态为日程创建失败
        try:
            candidate = Candidate.query.get(candidate_id)
            if candidate:
                candidate.status = 'schedule_failed'
                db.session.commit()
        except Exception as db_error:
            logger.error(f"更新面试者状态失败: {db_error}")
        
        return {
            'success': False,
            'error': str(e),
            'candidate_id': candidate_id
        }

@celery.task(bind=True, max_retries=2)
def update_interview_status_task(self, interview_id: int, new_status: str, result_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """更新面试状态任务
    
    Args:
        interview_id (int): 面试ID
        new_status (str): 新状态
        result_data (Optional[Dict[str, Any]]): 结果数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始更新面试状态，面试ID: {interview_id}, 新状态: {new_status}")
        
        # 获取面试信息
        interview = Interview.query.get(interview_id)
        if not interview:
            raise ValueError(f"未找到面试，ID: {interview_id}")
        
        candidate = interview.candidate
        if not candidate:
            raise ValueError(f"面试关联的面试者不存在，面试ID: {interview_id}")
        
        # 更新面试状态
        old_status = interview.status
        interview.update_status(new_status)
        
        # 如果是完成状态，设置结果
        if new_status == 'completed' and result_data:
            interview.set_result(
                result=result_data.get('result'),
                feedback=result_data.get('feedback'),
                rating=result_data.get('rating'),
                recommendation=result_data.get('recommendation')
            )
            
            # 更新面试者状态
            if result_data.get('recommendation') == 'hire':
                candidate.status = 'passed'
            elif result_data.get('recommendation') == 'reject':
                candidate.status = 'rejected'
            else:
                candidate.status = 'interview_completed'
        
        # 如果是取消状态
        elif new_status == 'cancelled':
            candidate.status = 'interview_cancelled'
            
            # 取消日历事件
            if interview.calendar_event_id:
                scheduler_service = SchedulerService()
                scheduler_service.cancel_interview(interview_id)
        
        db.session.commit()
        
        # 同步到多维表格
        try:
            from app.services import BitableService
            bitable_service = BitableService()
            
            # 更新面试者状态
            bitable_service.update_candidate_status(
                candidate.feishu_record_id,
                candidate.status
            )
            
            # 如果有面试结果，也更新到多维表格
            if new_status == 'completed' and result_data:
                bitable_service.update_interview_result(
                    candidate.feishu_record_id,
                    result_data
                )
            
            logger.info(f"多维表格同步成功，面试ID: {interview_id}")
        except Exception as e:
            logger.error(f"多维表格同步失败: {e}")
        
        # 发送状态更新通知
        try:
            from app.tasks.notification_tasks import send_interview_notification_task
            
            if new_status == 'completed':
                send_interview_notification_task.delay(
                    candidate.id,
                    'interview_completed',
                    {
                        'result': result_data.get('result') if result_data else 'N/A',
                        'completed_time': datetime.now().strftime('%Y-%m-%d %H:%M')
                    }
                )
            
            logger.info(f"状态更新通知已发送，面试ID: {interview_id}")
        except Exception as e:
            logger.error(f"发送状态更新通知失败: {e}")
        
        logger.info(f"面试状态更新成功，面试ID: {interview_id}, {old_status} -> {new_status}")
        
        return {
            'success': True,
            'message': '面试状态更新成功',
            'interview_id': interview_id,
            'old_status': old_status,
            'new_status': new_status
        }
        
    except Exception as e:
        logger.error(f"更新面试状态异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"状态更新失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'interview_id': interview_id
        }

@celery.task
def send_interview_reminders_task() -> Dict[str, Any]:
    """发送面试提醒任务
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始检查并发送面试提醒")
        
        # 获取即将到来的面试（1小时内）
        now = datetime.now()
        one_hour_later = now + timedelta(hours=1)
        
        upcoming_interviews = Interview.query.filter(
            Interview.status == 'scheduled',
            Interview.scheduled_time >= now,
            Interview.scheduled_time <= one_hour_later
        ).all()
        
        reminder_count = 0
        for interview in upcoming_interviews:
            try:
                # 检查是否已发送过提醒
                if not interview.reminder_sent:
                    send_reminder_notification_task.delay(
                        interview.id,
                        'before_interview'
                    )
                    
                    # 标记提醒已发送
                    interview.reminder_sent = True
                    reminder_count += 1
            except Exception as e:
                logger.error(f"发送面试提醒失败，面试ID: {interview.id}, 错误: {e}")
                continue
        
        # 提交数据库更改
        if reminder_count > 0:
            db.session.commit()
        
        logger.info(f"面试提醒检查完成，发送 {reminder_count} 个提醒")
        
        return {
            'success': True,
            'total_interviews': len(upcoming_interviews),
            'reminders_sent': reminder_count
        }
        
    except Exception as e:
        logger.error(f"发送面试提醒异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def reschedule_interview_task(interview_id: int, new_time: str, reason: Optional[str] = None) -> Dict[str, Any]:
    """重新安排面试任务
    
    Args:
        interview_id (int): 面试ID
        new_time (str): 新的面试时间
        reason (Optional[str]): 重新安排原因
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始重新安排面试，面试ID: {interview_id}")
        
        # 获取面试信息
        interview = Interview.query.get(interview_id)
        if not interview:
            raise ValueError(f"未找到面试，ID: {interview_id}")
        
        candidate = interview.candidate
        if not candidate:
            raise ValueError(f"面试关联的面试者不存在，面试ID: {interview_id}")
        
        # 解析新时间
        new_scheduled_time = datetime.fromisoformat(new_time)
        
        # 初始化日程服务
        scheduler_service = SchedulerService()
        
        # 重新安排面试
        result = scheduler_service.reschedule_interview(
            interview_id=interview_id,
            new_time=new_scheduled_time,
            reason=reason
        )
        
        if result['success']:
            # 更新面试状态
            interview.status = 'rescheduled'
            interview.reschedule_reason = reason
            interview.reschedule_count = (interview.reschedule_count or 0) + 1
            
            # 重置提醒状态
            interview.reminder_sent = False
            
            db.session.commit()
            
            # 发送重新安排通知
            from app.tasks.notification_tasks import send_interview_notification_task
            send_interview_notification_task.delay(
                candidate.id,
                'interview_scheduled',
                {
                    'scheduled_time': new_scheduled_time.strftime('%Y-%m-%d %H:%M'),
                    'location': interview.location,
                    'meeting_url': interview.meeting_url,
                    'rescheduled': True,
                    'reason': reason
                }
            )
            
            logger.info(f"面试重新安排成功，面试ID: {interview_id}")
            
            return {
                'success': True,
                'message': '面试重新安排成功',
                'interview_id': interview_id,
                'new_time': new_scheduled_time.isoformat(),
                'reason': reason
            }
        else:
            raise Exception(f"重新安排面试失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"重新安排面试异常: {e}")
        return {
            'success': False,
            'error': str(e),
            'interview_id': interview_id
        }

@celery.task
def cleanup_expired_interviews_task(days: int = 30) -> Dict[str, Any]:
    """清理过期面试任务
    
    Args:
        days (int): 过期天数
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始清理 {days} 天前的过期面试")
        
        # 计算过期时间
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # 查找过期的已完成或已取消面试
        expired_interviews = Interview.query.filter(
            Interview.updated_at < cutoff_date,
            Interview.status.in_(['completed', 'cancelled'])
        ).all()
        
        cleanup_count = 0
        for interview in expired_interviews:
            try:
                # 删除关联的日历事件（如果存在）
                if interview.calendar_event_id:
                    scheduler_service = SchedulerService()
                    scheduler_service.delete_calendar_event(interview.calendar_event_id)
                
                # 标记为已清理（而不是直接删除，保留历史记录）
                interview.status = 'archived'
                cleanup_count += 1
                
            except Exception as e:
                logger.error(f"清理面试失败，面试ID: {interview.id}, 错误: {e}")
                continue
        
        # 提交数据库更改
        if cleanup_count > 0:
            db.session.commit()
        
        logger.info(f"过期面试清理完成，处理 {cleanup_count} 个面试")
        
        return {
            'success': True,
            'total_expired': len(expired_interviews),
            'cleaned_count': cleanup_count,
            'days': days
        }
        
    except Exception as e:
        logger.error(f"清理过期面试异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

def _schedule_interview_reminders(interview_id: int) -> None:
    """安排面试提醒
    
    Args:
        interview_id (int): 面试ID
    """
    try:
        interview = Interview.query.get(interview_id)
        if not interview:
            return
        
        # 计算提醒时间（面试前1小时）
        reminder_time = interview.scheduled_time - timedelta(hours=1)
        
        # 如果提醒时间在未来，安排提醒任务
        if reminder_time > datetime.now():
            send_reminder_notification_task.apply_async(
                args=[interview_id, 'before_interview'],
                eta=reminder_time
            )
            logger.info(f"面试提醒已安排，面试ID: {interview_id}, 提醒时间: {reminder_time}")
        
    except Exception as e:
        logger.error(f"安排面试提醒失败: {e}")