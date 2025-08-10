#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书服务模块

提供飞书开放平台相关的API调用功能，包括机器人消息发送、用户信息获取等。
"""

import json
from typing import Dict, List, Optional, Any
from loguru import logger
from lark_oapi import Client
from lark_oapi.api.im.v1 import CreateMessageRequest, CreateMessageRequestBody
from lark_oapi.api.contact.v3 import GetUserRequest
from lark_oapi.api.calendar.v4 import CreateCalendarEventRequest, CreateCalendarEventRequestBody
from lark_oapi.api.docx.v1 import CreateDocumentRequest, CreateDocumentRequestBody
from app.config import Config

class FeishuService:
    """飞书服务类
    
    封装飞书开放平台的API调用，提供统一的接口。
    """
    
    def __init__(self):
        """初始化飞书客户端"""
        self.client = Client.builder() \
            .app_id(Config.FEISHU_APP_ID) \
            .app_secret(Config.FEISHU_APP_SECRET) \
            .build()
        
        logger.info("飞书服务初始化完成")
    
    def send_message(self, receive_id: str, msg_type: str, content: Dict[str, Any], 
                    receive_id_type: str = "user_id") -> bool:
        """发送消息
        
        Args:
            receive_id (str): 接收者ID
            msg_type (str): 消息类型（text, rich_text, card等）
            content (Dict[str, Any]): 消息内容
            receive_id_type (str): 接收者ID类型
            
        Returns:
            bool: 发送是否成功
        """
        try:
            request = CreateMessageRequest.builder() \
                .receive_id_type(receive_id_type) \
                .request_body(CreateMessageRequestBody.builder()
                    .receive_id(receive_id)
                    .msg_type(msg_type)
                    .content(json.dumps(content, ensure_ascii=False))
                    .build()) \
                .build()
            
            response = self.client.im.v1.message.create(request)
            
            if response.success():
                logger.info(f"消息发送成功，接收者: {receive_id}")
                return True
            else:
                logger.error(f"消息发送失败: {response.code} - {response.msg}")
                return False
                
        except Exception as e:
            logger.error(f"发送消息异常: {e}")
            return False
    
    def send_text_message(self, receive_id: str, text: str, 
                         receive_id_type: str = "user_id") -> bool:
        """发送文本消息
        
        Args:
            receive_id (str): 接收者ID
            text (str): 文本内容
            receive_id_type (str): 接收者ID类型
            
        Returns:
            bool: 发送是否成功
        """
        content = {"text": text}
        return self.send_message(receive_id, "text", content, receive_id_type)
    
    def send_card_message(self, receive_id: str, card_content: Dict[str, Any], 
                         receive_id_type: str = "user_id") -> bool:
        """发送卡片消息
        
        Args:
            receive_id (str): 接收者ID
            card_content (Dict[str, Any]): 卡片内容
            receive_id_type (str): 接收者ID类型
            
        Returns:
            bool: 发送是否成功
        """
        return self.send_message(receive_id, "interactive", card_content, receive_id_type)
    
    def get_user_info(self, user_id: str) -> Optional[Dict[str, Any]]:
        """获取用户信息
        
        Args:
            user_id (str): 用户ID
            
        Returns:
            Optional[Dict[str, Any]]: 用户信息或None
        """
        try:
            request = GetUserRequest.builder() \
                .user_id_type("user_id") \
                .user_id(user_id) \
                .build()
            
            response = self.client.contact.v3.user.get(request)
            
            if response.success():
                user_data = response.data.user
                return {
                    'user_id': user_data.user_id,
                    'name': user_data.name,
                    'email': user_data.email,
                    'mobile': user_data.mobile,
                    'department_ids': user_data.department_ids
                }
            else:
                logger.error(f"获取用户信息失败: {response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"获取用户信息异常: {e}")
            return None
    
    def create_calendar_event(self, summary: str, start_time: str, end_time: str, 
                             attendees: List[str], description: str = "", 
                             location: str = "") -> Optional[str]:
        """创建日程事件
        
        Args:
            summary (str): 事件标题
            start_time (str): 开始时间（ISO格式）
            end_time (str): 结束时间（ISO格式）
            attendees (List[str]): 参与者用户ID列表
            description (str): 事件描述
            location (str): 地点
            
        Returns:
            Optional[str]: 事件ID或None
        """
        try:
            # 构建参与者列表
            attendee_list = []
            for user_id in attendees:
                attendee_list.append({
                    "type": "user",
                    "user_id": user_id
                })
            
            event_data = {
                "summary": summary,
                "description": description,
                "start_time": {
                    "timestamp": start_time
                },
                "end_time": {
                    "timestamp": end_time
                },
                "attendee_ability": "can_see_others",
                "free_busy_status": "busy",
                "location": {
                    "name": location
                } if location else None,
                "attendees": attendee_list
            }
            
            # 移除None值
            event_data = {k: v for k, v in event_data.items() if v is not None}
            
            request = CreateCalendarEventRequest.builder() \
                .request_body(CreateCalendarEventRequestBody.builder()
                    .summary(summary)
                    .description(description)
                    .start_time(start_time)
                    .end_time(end_time)
                    .attendees(attendee_list)
                    .build()) \
                .build()
            
            response = self.client.calendar.v4.calendar_event.create(request)
            
            if response.success():
                event_id = response.data.event.event_id
                logger.info(f"日程创建成功，事件ID: {event_id}")
                return event_id
            else:
                logger.error(f"日程创建失败: {response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"创建日程异常: {e}")
            return None
    
    def create_document(self, title: str, content: str = "") -> Optional[Dict[str, str]]:
        """创建文档
        
        Args:
            title (str): 文档标题
            content (str): 文档内容
            
        Returns:
            Optional[Dict[str, str]]: 包含document_id和url的字典或None
        """
        try:
            request = CreateDocumentRequest.builder() \
                .request_body(CreateDocumentRequestBody.builder()
                    .title(title)
                    .content(content)
                    .build()) \
                .build()
            
            response = self.client.docx.v1.document.create(request)
            
            if response.success():
                doc_data = response.data.document
                result = {
                    'document_id': doc_data.document_id,
                    'url': doc_data.url
                }
                logger.info(f"文档创建成功，文档ID: {doc_data.document_id}")
                return result
            else:
                logger.error(f"文档创建失败: {response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"创建文档异常: {e}")
            return None
    
    def create_interview_notification_card(self, candidate_name: str, position: str, 
                                          interview_time: str, candidate_info: Dict[str, Any]) -> Dict[str, Any]:
        """创建面试通知卡片
        
        Args:
            candidate_name (str): 面试者姓名
            position (str): 应聘岗位
            interview_time (str): 面试时间
            candidate_info (Dict[str, Any]): 面试者详细信息
            
        Returns:
            Dict[str, Any]: 卡片内容
        """
        card_content = {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": "📋 面试者信息通知"
                },
                "template": "blue"
            },
            "elements": [
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": f"**面试者姓名：** {candidate_name}\n**应聘岗位：** {position}\n**面试时间：** {interview_time}"
                    }
                },
                {
                    "tag": "hr"
                },
                {
                    "tag": "div",
                    "text": {
                        "tag": "lark_md",
                        "content": self._format_candidate_info(candidate_info)
                    }
                },
                {
                    "tag": "action",
                    "actions": [
                        {
                            "tag": "button",
                            "text": {
                                "tag": "plain_text",
                                "content": "安排面试"
                            },
                            "type": "primary",
                            "value": {
                                "action": "schedule_interview",
                                "candidate_id": candidate_info.get('id')
                            }
                        },
                        {
                            "tag": "button",
                            "text": {
                                "tag": "plain_text",
                                "content": "暂不面试"
                            },
                            "type": "default",
                            "value": {
                                "action": "reject_interview",
                                "candidate_id": candidate_info.get('id')
                            }
                        }
                    ]
                }
            ]
        }
        
        return card_content
    
    def _format_candidate_info(self, candidate_info: Dict[str, Any]) -> str:
        """格式化面试者信息
        
        Args:
            candidate_info (Dict[str, Any]): 面试者信息
            
        Returns:
            str: 格式化后的信息
        """
        info_lines = []
        
        if candidate_info.get('email'):
            info_lines.append(f"**邮箱：** {candidate_info['email']}")
        
        if candidate_info.get('phone'):
            info_lines.append(f"**电话：** {candidate_info['phone']}")
        
        if candidate_info.get('expected_salary'):
            info_lines.append(f"**期望薪资：** {candidate_info['expected_salary']}")
        
        if candidate_info.get('earliest_start_date'):
            info_lines.append(f"**最早到岗时间：** {candidate_info['earliest_start_date']}")
        
        if candidate_info.get('current_company'):
            info_lines.append(f"**当前公司：** {candidate_info['current_company']}")
        
        if candidate_info.get('work_experience'):
            info_lines.append(f"**工作年限：** {candidate_info['work_experience']}年")
        
        if candidate_info.get('additional_info'):
            info_lines.append(f"**其他信息：** {candidate_info['additional_info']}")
        
        return "\n".join(info_lines)
    
    def verify_webhook_token(self, token: str) -> bool:
        """验证Webhook令牌
        
        Args:
            token (str): 待验证的令牌
            
        Returns:
            bool: 验证是否通过
        """
        return token == Config.FEISHU_VERIFICATION_TOKEN
    
    @staticmethod
    def get_instance():
        """获取飞书服务单例
        
        Returns:
            FeishuService: 飞书服务实例
        """
        if not hasattr(FeishuService, '_instance'):
            FeishuService._instance = FeishuService()
        return FeishuService._instance