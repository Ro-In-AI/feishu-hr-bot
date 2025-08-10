#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试数据模型

定义了面试的数据结构和相关操作方法。
"""

from datetime import datetime, timedelta
from app import db
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship

class Interview(db.Model):
    """面试模型
    
    存储面试的详细信息，包括时间、地点、面试官、结果等。
    """
    
    __tablename__ = 'interviews'
    
    # 基础字段
    id = Column(Integer, primary_key=True, comment='主键ID')
    candidate_id = Column(Integer, ForeignKey('candidates.id'), nullable=False, comment='面试者ID')
    
    # 面试基本信息
    title = Column(String(200), nullable=False, comment='面试标题')
    interview_type = Column(String(50), default='technical', comment='面试类型：technical/hr/final')
    round_number = Column(Integer, default=1, comment='面试轮次')
    
    # 时间安排
    scheduled_at = Column(DateTime, nullable=False, comment='面试时间')
    duration = Column(Integer, default=60, comment='面试时长（分钟）')
    timezone = Column(String(50), default='Asia/Shanghai', comment='时区')
    
    # 面试方式和地点
    interview_mode = Column(String(50), default='online', comment='面试方式：online/offline/hybrid')
    meeting_room = Column(String(100), comment='会议室')
    meeting_url = Column(String(500), comment='会议链接')
    meeting_id = Column(String(100), comment='会议ID')
    meeting_password = Column(String(50), comment='会议密码')
    
    # 面试官信息
    interviewer_id = Column(String(100), nullable=False, comment='主面试官飞书用户ID')
    interviewer_name = Column(String(100), nullable=False, comment='主面试官姓名')
    co_interviewers = Column(Text, comment='协同面试官（JSON格式）')
    
    # 面试文档
    interview_doc_url = Column(String(500), comment='面试文档链接')
    interview_doc_id = Column(String(100), comment='面试文档ID')
    
    # 状态和结果
    status = Column(String(50), default='scheduled', comment='状态：scheduled/in_progress/completed/cancelled/rescheduled')
    result = Column(String(50), comment='面试结果：pass/fail/pending')
    score = Column(Integer, comment='面试评分（1-10）')
    feedback = Column(Text, comment='面试反馈')
    
    # 飞书相关
    feishu_event_id = Column(String(100), comment='飞书日程事件ID')
    feishu_doc_token = Column(String(100), comment='飞书文档Token')
    
    # 通知状态
    reminder_sent = Column(Boolean, default=False, comment='是否已发送提醒')
    confirmation_sent = Column(Boolean, default=False, comment='是否已发送确认')
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    
    # 关联关系
    candidate = relationship('Candidate', back_populates='interviews')
    
    def __repr__(self):
        return f'<Interview {self.title} - {self.scheduled_at}>'
    
    def to_dict(self):
        """转换为字典格式
        
        Returns:
            dict: 面试信息字典
        """
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'title': self.title,
            'interview_type': self.interview_type,
            'round_number': self.round_number,
            'scheduled_at': self.scheduled_at.isoformat() if self.scheduled_at else None,
            'duration': self.duration,
            'timezone': self.timezone,
            'interview_mode': self.interview_mode,
            'meeting_room': self.meeting_room,
            'meeting_url': self.meeting_url,
            'meeting_id': self.meeting_id,
            'interviewer_id': self.interviewer_id,
            'interviewer_name': self.interviewer_name,
            'co_interviewers': self.co_interviewers,
            'interview_doc_url': self.interview_doc_url,
            'status': self.status,
            'result': self.result,
            'score': self.score,
            'feedback': self.feedback,
            'feishu_event_id': self.feishu_event_id,
            'feishu_doc_token': self.feishu_doc_token,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def create_interview(cls, candidate_id, interviewer_id, interviewer_name, 
                        scheduled_at, interview_type='technical', **kwargs):
        """创建面试
        
        Args:
            candidate_id (int): 面试者ID
            interviewer_id (str): 面试官ID
            interviewer_name (str): 面试官姓名
            scheduled_at (datetime): 面试时间
            interview_type (str): 面试类型
            **kwargs: 其他参数
            
        Returns:
            Interview: 面试实例
        """
        # 获取面试者信息生成标题
        from app.models.candidate import Candidate
        candidate = Candidate.query.get(candidate_id)
        title = f"{candidate.name} - {candidate.position} - {interview_type.title()}面试"
        
        interview = cls(
            candidate_id=candidate_id,
            title=title,
            interview_type=interview_type,
            scheduled_at=scheduled_at,
            interviewer_id=interviewer_id,
            interviewer_name=interviewer_name,
            **kwargs
        )
        
        return interview
    
    def update_status(self, new_status):
        """更新面试状态
        
        Args:
            new_status (str): 新状态
        """
        self.status = new_status
        self.updated_at = datetime.utcnow()
    
    def set_result(self, result, score=None, feedback=None):
        """设置面试结果
        
        Args:
            result (str): 面试结果
            score (int, optional): 评分
            feedback (str, optional): 反馈
        """
        self.result = result
        if score is not None:
            self.score = score
        if feedback:
            self.feedback = feedback
        self.status = 'completed'
        self.updated_at = datetime.utcnow()
    
    def reschedule(self, new_time):
        """重新安排面试时间
        
        Args:
            new_time (datetime): 新的面试时间
        """
        self.scheduled_at = new_time
        self.status = 'rescheduled'
        self.updated_at = datetime.utcnow()
    
    def cancel(self, reason=None):
        """取消面试
        
        Args:
            reason (str, optional): 取消原因
        """
        self.status = 'cancelled'
        if reason:
            self.feedback = f"取消原因: {reason}"
        self.updated_at = datetime.utcnow()
    
    def set_meeting_info(self, meeting_url=None, meeting_id=None, 
                        meeting_password=None, meeting_room=None):
        """设置会议信息
        
        Args:
            meeting_url (str, optional): 会议链接
            meeting_id (str, optional): 会议ID
            meeting_password (str, optional): 会议密码
            meeting_room (str, optional): 会议室
        """
        if meeting_url:
            self.meeting_url = meeting_url
        if meeting_id:
            self.meeting_id = meeting_id
        if meeting_password:
            self.meeting_password = meeting_password
        if meeting_room:
            self.meeting_room = meeting_room
        self.updated_at = datetime.utcnow()
    
    def set_feishu_info(self, event_id=None, doc_token=None, doc_url=None):
        """设置飞书相关信息
        
        Args:
            event_id (str, optional): 飞书日程事件ID
            doc_token (str, optional): 飞书文档Token
            doc_url (str, optional): 飞书文档URL
        """
        if event_id:
            self.feishu_event_id = event_id
        if doc_token:
            self.feishu_doc_token = doc_token
        if doc_url:
            self.interview_doc_url = doc_url
        self.updated_at = datetime.utcnow()
    
    @property
    def end_time(self):
        """面试结束时间
        
        Returns:
            datetime: 面试结束时间
        """
        return self.scheduled_at + timedelta(minutes=self.duration)
    
    @property
    def is_upcoming(self):
        """是否为即将到来的面试
        
        Returns:
            bool: 是否即将到来
        """
        return self.scheduled_at > datetime.utcnow() and self.status == 'scheduled'
    
    @property
    def is_overdue(self):
        """是否已过期
        
        Returns:
            bool: 是否已过期
        """
        return self.end_time < datetime.utcnow() and self.status in ['scheduled', 'in_progress']
    
    @staticmethod
    def get_upcoming_interviews(hours=24):
        """获取即将到来的面试
        
        Args:
            hours (int): 未来多少小时内的面试
            
        Returns:
            list: 面试列表
        """
        future_time = datetime.utcnow() + timedelta(hours=hours)
        return Interview.query.filter(
            Interview.scheduled_at.between(datetime.utcnow(), future_time),
            Interview.status == 'scheduled'
        ).all()
    
    @staticmethod
    def get_by_candidate(candidate_id):
        """获取面试者的所有面试
        
        Args:
            candidate_id (int): 面试者ID
            
        Returns:
            list: 面试列表
        """
        return Interview.query.filter_by(candidate_id=candidate_id).order_by(Interview.scheduled_at.desc()).all()
    
    @staticmethod
    def get_by_interviewer(interviewer_id):
        """获取面试官的所有面试
        
        Args:
            interviewer_id (str): 面试官ID
            
        Returns:
            list: 面试列表
        """
        return Interview.query.filter_by(interviewer_id=interviewer_id).order_by(Interview.scheduled_at.desc()).all()