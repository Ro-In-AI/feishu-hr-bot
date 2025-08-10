#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
后台任务模块

提供异步任务处理功能。
"""

from .email_tasks import (
    send_interview_email_task,
    check_email_replies_task,
    process_email_reply_task
)

from .notification_tasks import (
    send_interview_notification_task,
    send_reminder_notification_task
)

from .scheduler_tasks import (
    create_interview_schedule_task,
    update_interview_status_task,
    send_interview_reminders_task
)

from .bitable_tasks import (
    sync_candidates_task,
    update_candidate_info_task,
    update_interview_result_task
)

__all__ = [
    # 邮件任务
    'send_interview_email_task',
    'check_email_replies_task', 
    'process_email_reply_task',
    
    # 通知任务
    'send_interview_notification_task',
    'send_reminder_notification_task',
    
    # 日程任务
    'create_interview_schedule_task',
    'update_interview_status_task',
    'send_interview_reminders_task',
    
    # 多维表格任务
    'sync_candidates_task',
    'update_candidate_info_task',
    'update_interview_result_task'
]