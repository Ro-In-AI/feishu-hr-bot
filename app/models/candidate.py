#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试者数据模型

定义了面试者的数据结构和相关操作方法。
"""

from datetime import datetime
from app import db
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.orm import relationship

class Candidate(db.Model):
    """面试者模型
    
    存储面试者的基本信息、联系方式、应聘信息等。
    """
    
    __tablename__ = 'candidates'
    
    # 基础字段
    id = Column(Integer, primary_key=True, comment='主键ID')
    feishu_record_id = Column(String(64), unique=True, nullable=False, comment='飞书多维表格记录ID')
    
    # 个人信息
    name = Column(String(100), nullable=False, comment='姓名')
    email = Column(String(255), nullable=False, comment='邮箱')
    phone = Column(String(20), comment='电话号码')
    
    # 应聘信息
    position = Column(String(100), nullable=False, comment='应聘岗位')
    department = Column(String(100), comment='应聘部门')
    resume_url = Column(String(500), comment='简历链接')
    
    # 状态信息
    status = Column(String(50), default='pending', comment='状态：pending/email_sent/replied/interviewed/hired/rejected')
    source = Column(String(100), comment='来源渠道')
    
    # 面试者回复信息
    expected_salary = Column(Float, comment='期望薪资')
    earliest_start_date = Column(DateTime, comment='最早到岗时间')
    current_company = Column(String(200), comment='当前公司')
    work_experience = Column(Integer, comment='工作年限')
    additional_info = Column(Text, comment='其他信息')
    
    # 邮件相关
    email_sent_at = Column(DateTime, comment='邮件发送时间')
    email_replied_at = Column(DateTime, comment='邮件回复时间')
    email_thread_id = Column(String(100), comment='邮件线程ID')
    
    # 面试官信息
    interviewer_id = Column(String(100), comment='面试官飞书用户ID')
    interviewer_name = Column(String(100), comment='面试官姓名')
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    
    # 关联关系
    interviews = relationship('Interview', back_populates='candidate', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Candidate {self.name} - {self.position}>'
    
    def to_dict(self):
        """转换为字典格式
        
        Returns:
            dict: 面试者信息字典
        """
        return {
            'id': self.id,
            'feishu_record_id': self.feishu_record_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'position': self.position,
            'department': self.department,
            'resume_url': self.resume_url,
            'status': self.status,
            'source': self.source,
            'expected_salary': self.expected_salary,
            'earliest_start_date': self.earliest_start_date.isoformat() if self.earliest_start_date else None,
            'current_company': self.current_company,
            'work_experience': self.work_experience,
            'additional_info': self.additional_info,
            'email_sent_at': self.email_sent_at.isoformat() if self.email_sent_at else None,
            'email_replied_at': self.email_replied_at.isoformat() if self.email_replied_at else None,
            'interviewer_id': self.interviewer_id,
            'interviewer_name': self.interviewer_name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def create_from_feishu_record(cls, record_data):
        """从飞书多维表格记录创建面试者
        
        Args:
            record_data (dict): 飞书记录数据
            
        Returns:
            Candidate: 面试者实例
        """
        candidate = cls(
            feishu_record_id=record_data.get('record_id'),
            name=record_data.get('name'),
            email=record_data.get('email'),
            phone=record_data.get('phone'),
            position=record_data.get('position'),
            department=record_data.get('department'),
            resume_url=record_data.get('resume_url'),
            source=record_data.get('source')
        )
        return candidate
    
    def update_from_email_reply(self, reply_data):
        """根据邮件回复更新面试者信息
        
        Args:
            reply_data (dict): 邮件回复解析数据
        """
        if reply_data.get('expected_salary'):
            self.expected_salary = reply_data['expected_salary']
        
        if reply_data.get('earliest_start_date'):
            self.earliest_start_date = reply_data['earliest_start_date']
        
        if reply_data.get('current_company'):
            self.current_company = reply_data['current_company']
        
        if reply_data.get('work_experience'):
            self.work_experience = reply_data['work_experience']
        
        if reply_data.get('additional_info'):
            self.additional_info = reply_data['additional_info']
        
        self.email_replied_at = datetime.utcnow()
        self.status = 'replied'
        self.updated_at = datetime.utcnow()
    
    def mark_email_sent(self, thread_id=None):
        """标记邮件已发送
        
        Args:
            thread_id (str, optional): 邮件线程ID
        """
        self.email_sent_at = datetime.utcnow()
        self.status = 'email_sent'
        if thread_id:
            self.email_thread_id = thread_id
        self.updated_at = datetime.utcnow()
    
    def assign_interviewer(self, interviewer_id, interviewer_name):
        """分配面试官
        
        Args:
            interviewer_id (str): 面试官飞书用户ID
            interviewer_name (str): 面试官姓名
        """
        self.interviewer_id = interviewer_id
        self.interviewer_name = interviewer_name
        self.updated_at = datetime.utcnow()
    
    def update_status(self, new_status):
        """更新状态
        
        Args:
            new_status (str): 新状态
        """
        self.status = new_status
        self.updated_at = datetime.utcnow()
    
    @staticmethod
    def get_by_feishu_record_id(record_id):
        """根据飞书记录ID获取面试者
        
        Args:
            record_id (str): 飞书记录ID
            
        Returns:
            Candidate: 面试者实例或None
        """
        return Candidate.query.filter_by(feishu_record_id=record_id).first()
    
    @staticmethod
    def get_by_email(email):
        """根据邮箱获取面试者
        
        Args:
            email (str): 邮箱地址
            
        Returns:
            Candidate: 面试者实例或None
        """
        return Candidate.query.filter_by(email=email).first()
    
    @staticmethod
    def get_pending_candidates():
        """获取待处理的面试者
        
        Returns:
            list: 待处理面试者列表
        """
        return Candidate.query.filter_by(status='pending').all()
    
    @staticmethod
    def get_replied_candidates():
        """获取已回复的面试者
        
        Returns:
            list: 已回复面试者列表
        """
        return Candidate.query.filter_by(status='replied').all()