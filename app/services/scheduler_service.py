#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日程服务模块

提供面试日程创建、管理等功能。
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from loguru import logger
from app.services.feishu_service import FeishuService
from app.models.interview import Interview
from app.models.candidate import Candidate
from app import db

class SchedulerService:
    """日程服务类
    
    负责面试日程的创建、更新、管理等功能。
    """
    
    def __init__(self):
        """初始化日程服务"""
        self.feishu_service = FeishuService.get_instance()
        logger.info("日程服务初始化完成")
    
    def create_interview_schedule(self, candidate_id: int, interviewer_id: str, 
                                 interviewer_name: str, interview_time: datetime,
                                 duration: int = 60, interview_type: str = "technical",
                                 meeting_mode: str = "online") -> Optional[Interview]:
        """创建面试日程
        
        Args:
            candidate_id (int): 面试者ID
            interviewer_id (str): 面试官飞书用户ID
            interviewer_name (str): 面试官姓名
            interview_time (datetime): 面试时间
            duration (int): 面试时长（分钟）
            interview_type (str): 面试类型
            meeting_mode (str): 会议模式
            
        Returns:
            Optional[Interview]: 创建的面试对象或None
        """
        try:
            # 获取面试者信息
            candidate = Candidate.query.get(candidate_id)
            if not candidate:
                logger.error(f"未找到面试者: {candidate_id}")
                return None
            
            # 创建面试记录
            interview = Interview.create_interview(
                candidate_id=candidate_id,
                interviewer_id=interviewer_id,
                interviewer_name=interviewer_name,
                scheduled_at=interview_time,
                interview_type=interview_type,
                duration=duration,
                interview_mode=meeting_mode
            )
            
            # 保存到数据库
            db.session.add(interview)
            db.session.commit()
            
            # 创建飞书日程事件
            event_id = self._create_feishu_calendar_event(interview, candidate)
            if event_id:
                interview.set_feishu_info(event_id=event_id)
                db.session.commit()
            
            # 创建面试文档
            doc_info = self._create_interview_document(interview, candidate)
            if doc_info:
                interview.set_feishu_info(
                    doc_token=doc_info['document_id'],
                    doc_url=doc_info['url']
                )
                db.session.commit()
            
            # 设置会议信息（如果是在线面试）
            if meeting_mode == "online":
                meeting_info = self._generate_meeting_info(interview)
                interview.set_meeting_info(**meeting_info)
                db.session.commit()
            
            logger.info(f"面试日程创建成功: {interview.id}")
            return interview
            
        except Exception as e:
            logger.error(f"创建面试日程异常: {e}")
            db.session.rollback()
            return None
    
    def reschedule_interview(self, interview_id: int, new_time: datetime) -> bool:
        """重新安排面试时间
        
        Args:
            interview_id (int): 面试ID
            new_time (datetime): 新的面试时间
            
        Returns:
            bool: 重新安排是否成功
        """
        try:
            interview = Interview.query.get(interview_id)
            if not interview:
                logger.error(f"未找到面试: {interview_id}")
                return False
            
            # 更新面试时间
            old_time = interview.scheduled_at
            interview.reschedule(new_time)
            
            # 更新飞书日程（如果存在）
            if interview.feishu_event_id:
                success = self._update_feishu_calendar_event(
                    interview.feishu_event_id, 
                    new_time, 
                    new_time + timedelta(minutes=interview.duration)
                )
                if not success:
                    logger.warning(f"更新飞书日程失败: {interview.feishu_event_id}")
            
            db.session.commit()
            
            logger.info(f"面试重新安排成功: {interview_id}, {old_time} -> {new_time}")
            return True
            
        except Exception as e:
            logger.error(f"重新安排面试异常: {e}")
            db.session.rollback()
            return False
    
    def cancel_interview(self, interview_id: int, reason: str = "") -> bool:
        """取消面试
        
        Args:
            interview_id (int): 面试ID
            reason (str): 取消原因
            
        Returns:
            bool: 取消是否成功
        """
        try:
            interview = Interview.query.get(interview_id)
            if not interview:
                logger.error(f"未找到面试: {interview_id}")
                return False
            
            # 取消面试
            interview.cancel(reason)
            
            # 取消飞书日程（如果存在）
            if interview.feishu_event_id:
                success = self._cancel_feishu_calendar_event(interview.feishu_event_id)
                if not success:
                    logger.warning(f"取消飞书日程失败: {interview.feishu_event_id}")
            
            db.session.commit()
            
            logger.info(f"面试取消成功: {interview_id}")
            return True
            
        except Exception as e:
            logger.error(f"取消面试异常: {e}")
            db.session.rollback()
            return False
    
    def get_upcoming_interviews(self, hours: int = 24) -> List[Interview]:
        """获取即将到来的面试
        
        Args:
            hours (int): 未来多少小时内的面试
            
        Returns:
            List[Interview]: 面试列表
        """
        return Interview.get_upcoming_interviews(hours)
    
    def send_interview_reminders(self) -> int:
        """发送面试提醒
        
        Returns:
            int: 发送提醒的数量
        """
        try:
            # 获取24小时内的面试
            upcoming_interviews = self.get_upcoming_interviews(24)
            reminder_count = 0
            
            for interview in upcoming_interviews:
                if not interview.reminder_sent:
                    success = self._send_interview_reminder(interview)
                    if success:
                        interview.reminder_sent = True
                        reminder_count += 1
            
            db.session.commit()
            
            logger.info(f"发送面试提醒完成，共 {reminder_count} 条")
            return reminder_count
            
        except Exception as e:
            logger.error(f"发送面试提醒异常: {e}")
            return 0
    
    def _create_feishu_calendar_event(self, interview: Interview, candidate: Candidate) -> Optional[str]:
        """创建飞书日程事件
        
        Args:
            interview (Interview): 面试对象
            candidate (Candidate): 面试者对象
            
        Returns:
            Optional[str]: 事件ID或None
        """
        try:
            # 计算时间戳
            start_timestamp = int(interview.scheduled_at.timestamp())
            end_timestamp = int(interview.end_time.timestamp())
            
            # 构建参与者列表
            attendees = [interview.interviewer_id]
            
            # 构建描述
            description = f"""
面试信息：
面试者：{candidate.name}
应聘岗位：{candidate.position}
面试类型：{interview.interview_type}
面试方式：{interview.interview_mode}

面试者信息：
邮箱：{candidate.email}
电话：{candidate.phone or '未提供'}
期望薪资：{candidate.expected_salary or '未提供'}
最早到岗时间：{candidate.earliest_start_date or '未提供'}
            """.strip()
            
            # 构建地点信息
            location = ""
            if interview.interview_mode == "online":
                location = "在线面试"
                if interview.meeting_url:
                    location += f" - {interview.meeting_url}"
            elif interview.meeting_room:
                location = interview.meeting_room
            
            # 创建日程事件
            event_id = self.feishu_service.create_calendar_event(
                summary=interview.title,
                start_time=str(start_timestamp),
                end_time=str(end_timestamp),
                attendees=attendees,
                description=description,
                location=location
            )
            
            return event_id
            
        except Exception as e:
            logger.error(f"创建飞书日程事件异常: {e}")
            return None
    
    def _create_interview_document(self, interview: Interview, candidate: Candidate) -> Optional[Dict[str, str]]:
        """创建面试文档
        
        Args:
            interview (Interview): 面试对象
            candidate (Candidate): 面试者对象
            
        Returns:
            Optional[Dict[str, str]]: 文档信息或None
        """
        try:
            # 生成文档标题
            doc_title = f"{candidate.name} - {candidate.position} - 面试记录"
            
            # 生成文档内容模板
            doc_content = f"""
# {candidate.name} - {candidate.position} 面试记录

## 基本信息
- **面试者姓名**: {candidate.name}
- **应聘岗位**: {candidate.position}
- **面试时间**: {interview.scheduled_at.strftime('%Y-%m-%d %H:%M')}
- **面试官**: {interview.interviewer_name}
- **面试类型**: {interview.interview_type}
- **面试方式**: {interview.interview_mode}

## 面试者信息
- **邮箱**: {candidate.email}
- **电话**: {candidate.phone or '未提供'}
- **期望薪资**: {candidate.expected_salary or '未提供'}
- **最早到岗时间**: {candidate.earliest_start_date or '未提供'}
- **当前公司**: {candidate.current_company or '未提供'}
- **工作年限**: {candidate.work_experience or '未提供'}年

## 面试记录

### 技术能力评估
- [ ] 专业技能
- [ ] 项目经验
- [ ] 问题解决能力
- [ ] 学习能力

### 综合素质评估
- [ ] 沟通表达
- [ ] 团队协作
- [ ] 工作态度
- [ ] 发展潜力

### 面试问题记录
1. 
2. 
3. 

### 面试官评价

**优点**:

**不足**:

**建议**:

### 面试结果
- [ ] 通过
- [ ] 不通过
- [ ] 待定

**评分**: ___/10

**最终意见**:
            """.strip()
            
            # 创建文档
            doc_info = self.feishu_service.create_document(doc_title, doc_content)
            
            return doc_info
            
        except Exception as e:
            logger.error(f"创建面试文档异常: {e}")
            return None
    
    def _generate_meeting_info(self, interview: Interview) -> Dict[str, str]:
        """生成会议信息
        
        Args:
            interview (Interview): 面试对象
            
        Returns:
            Dict[str, str]: 会议信息
        """
        # 这里可以集成实际的会议系统API（如腾讯会议、Zoom等）
        # 目前返回模拟的会议信息
        meeting_id = f"interview_{interview.id}_{int(interview.scheduled_at.timestamp())}"
        meeting_url = f"https://meeting.example.com/join/{meeting_id}"
        meeting_password = f"{interview.id:04d}"
        
        return {
            'meeting_url': meeting_url,
            'meeting_id': meeting_id,
            'meeting_password': meeting_password
        }
    
    def _update_feishu_calendar_event(self, event_id: str, start_time: datetime, end_time: datetime) -> bool:
        """更新飞书日程事件
        
        Args:
            event_id (str): 事件ID
            start_time (datetime): 新开始时间
            end_time (datetime): 新结束时间
            
        Returns:
            bool: 更新是否成功
        """
        # 这里需要调用飞书API更新日程
        # 由于飞书SDK可能没有直接的更新接口，这里返回True作为示例
        logger.info(f"更新飞书日程事件: {event_id}")
        return True
    
    def _cancel_feishu_calendar_event(self, event_id: str) -> bool:
        """取消飞书日程事件
        
        Args:
            event_id (str): 事件ID
            
        Returns:
            bool: 取消是否成功
        """
        # 这里需要调用飞书API取消日程
        # 由于飞书SDK可能没有直接的取消接口，这里返回True作为示例
        logger.info(f"取消飞书日程事件: {event_id}")
        return True
    
    def _send_interview_reminder(self, interview: Interview) -> bool:
        """发送面试提醒
        
        Args:
            interview (Interview): 面试对象
            
        Returns:
            bool: 发送是否成功
        """
        try:
            # 获取面试者信息
            candidate = interview.candidate
            
            # 构建提醒消息
            reminder_text = f"""
📅 面试提醒

面试者：{candidate.name}
应聘岗位：{candidate.position}
面试时间：{interview.scheduled_at.strftime('%Y-%m-%d %H:%M')}
面试方式：{interview.interview_mode}

请提前准备面试相关材料。
            """.strip()
            
            # 发送给面试官
            success = self.feishu_service.send_text_message(
                receive_id=interview.interviewer_id,
                text=reminder_text
            )
            
            return success
            
        except Exception as e:
            logger.error(f"发送面试提醒异常: {e}")
            return False
    
    @staticmethod
    def get_instance():
        """获取日程服务单例
        
        Returns:
            SchedulerService: 日程服务实例
        """
        if not hasattr(SchedulerService, '_instance'):
            SchedulerService._instance = SchedulerService()
        return SchedulerService._instance