#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Webhook控制器

处理飞书机器人的Webhook回调事件。
"""

from flask import Blueprint, request, jsonify
from typing import Dict, Any
from loguru import logger
import json

from app.config import Config
from app.services import FeishuService
from app.tasks.scheduler_tasks import create_interview_schedule_task, update_interview_status_task
from app.tasks.notification_tasks import send_interview_notification_task
from app.models import Candidate, Interview, db
from app.utils import Validators

# 创建蓝图
webhook_bp = Blueprint('webhook', __name__, url_prefix='/webhook')

@webhook_bp.route('/feishu', methods=['POST'])
def handle_feishu_webhook():
    """处理飞书Webhook回调
    
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        # 获取请求数据
        data = request.get_json()
        if not data:
            logger.warning("收到空的Webhook请求")
            return jsonify({'error': 'Empty request data'}), 400
        
        logger.info(f"收到飞书Webhook请求: {json.dumps(data, ensure_ascii=False)}")
        
        # 验证Webhook令牌
        if not _verify_webhook_token(request):
            logger.warning("Webhook令牌验证失败")
            return jsonify({'error': 'Invalid token'}), 401
        
        # 处理URL验证请求
        if data.get('type') == 'url_verification':
            challenge = data.get('challenge')
            if challenge:
                logger.info("处理URL验证请求")
                return jsonify({'challenge': challenge})
            else:
                return jsonify({'error': 'Missing challenge'}), 400
        
        # 处理事件回调
        if data.get('type') == 'event_callback':
            event = data.get('event', {})
            event_type = event.get('type')
            
            logger.info(f"处理事件回调，类型: {event_type}")
            
            # 处理不同类型的事件
            if event_type == 'message':
                return _handle_message_event(event)
            elif event_type == 'card_action':
                return _handle_card_action_event(event)
            elif event_type == 'approval':
                return _handle_approval_event(event)
            else:
                logger.info(f"未处理的事件类型: {event_type}")
                return jsonify({'message': 'Event received'})
        
        # 处理其他类型的请求
        logger.info(f"未处理的请求类型: {data.get('type')}")
        return jsonify({'message': 'Request received'})
        
    except Exception as e:
        logger.error(f"处理Webhook请求异常: {e}")
        return jsonify({'error': 'Internal server error'}), 500

def _verify_webhook_token(request) -> bool:
    """验证Webhook令牌
    
    Args:
        request: Flask请求对象
        
    Returns:
        bool: 验证结果
    """
    try:
        # 从请求头获取令牌
        token = request.headers.get('X-Lark-Request-Token')
        if not token:
            return False
        
        # 验证令牌
        feishu_service = FeishuService()
        return feishu_service.verify_webhook_token(token, request.get_data())
        
    except Exception as e:
        logger.error(f"验证Webhook令牌异常: {e}")
        return False

def _handle_message_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """处理消息事件
    
    Args:
        event (Dict[str, Any]): 事件数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        message = event.get('message', {})
        message_type = message.get('message_type')
        content = message.get('content')
        sender = event.get('sender', {})
        
        logger.info(f"收到消息，类型: {message_type}, 发送者: {sender.get('sender_id', {})}")
        
        # 只处理文本消息
        if message_type == 'text':
            text_content = json.loads(content).get('text', '') if content else ''
            
            # 处理面试相关指令
            if '面试' in text_content or 'interview' in text_content.lower():
                return _handle_interview_command(text_content, sender)
            
            # 处理帮助指令
            if '帮助' in text_content or 'help' in text_content.lower():
                return _send_help_message(sender)
        
        return jsonify({'message': 'Message processed'})
        
    except Exception as e:
        logger.error(f"处理消息事件异常: {e}")
        return jsonify({'error': 'Failed to process message'}), 500

def _handle_card_action_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """处理卡片交互事件
    
    Args:
        event (Dict[str, Any]): 事件数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        action = event.get('action', {})
        action_value = action.get('value', {})
        action_type = action_value.get('action_type')
        
        logger.info(f"收到卡片交互，动作类型: {action_type}")
        
        # 处理面试决策
        if action_type == 'schedule_interview':
            return _handle_schedule_interview_action(action_value)
        elif action_type == 'reject_candidate':
            return _handle_reject_candidate_action(action_value)
        elif action_type == 'request_more_info':
            return _handle_request_more_info_action(action_value)
        
        return jsonify({'message': 'Card action processed'})
        
    except Exception as e:
        logger.error(f"处理卡片交互事件异常: {e}")
        return jsonify({'error': 'Failed to process card action'}), 500

def _handle_approval_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """处理审批事件
    
    Args:
        event (Dict[str, Any]): 事件数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        approval_code = event.get('approval_code')
        status = event.get('status')
        
        logger.info(f"收到审批事件，审批码: {approval_code}, 状态: {status}")
        
        # 这里可以处理面试审批相关逻辑
        # 例如：面试安排审批、候选人录用审批等
        
        return jsonify({'message': 'Approval event processed'})
        
    except Exception as e:
        logger.error(f"处理审批事件异常: {e}")
        return jsonify({'error': 'Failed to process approval'}), 500

def _handle_interview_command(text: str, sender: Dict[str, Any]) -> Dict[str, Any]:
    """处理面试相关指令
    
    Args:
        text (str): 消息文本
        sender (Dict[str, Any]): 发送者信息
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        sender_id = sender.get('sender_id', {}).get('user_id')
        if not sender_id:
            return jsonify({'error': 'Invalid sender'}), 400
        
        # 初始化飞书服务
        feishu_service = FeishuService()
        
        # 查询面试官的面试安排
        if '我的面试' in text or 'my interviews' in text.lower():
            interviews = Interview.get_interviewer_interviews(sender_id)
            
            if interviews:
                # 发送面试列表卡片
                card_content = _build_interview_list_card(interviews)
                feishu_service.send_card_message(
                    sender_id,
                    card_content,
                    '您的面试安排'
                )
            else:
                feishu_service.send_text_message(
                    sender_id,
                    '您暂时没有安排的面试。'
                )
        
        # 查询待处理的面试者
        elif '待处理' in text or 'pending' in text.lower():
            candidates = Candidate.get_by_status('pending_interview')
            
            if candidates:
                # 发送待处理面试者列表
                for candidate in candidates[:5]:  # 限制显示数量
                    card_content = feishu_service.generate_interview_notification_card(
                        candidate.to_dict(),
                        'candidate_replied'
                    )
                    feishu_service.send_card_message(
                        sender_id,
                        card_content,
                        f'待处理面试者：{candidate.name}'
                    )
            else:
                feishu_service.send_text_message(
                    sender_id,
                    '暂时没有待处理的面试者。'
                )
        
        return jsonify({'message': 'Interview command processed'})
        
    except Exception as e:
        logger.error(f"处理面试指令异常: {e}")
        return jsonify({'error': 'Failed to process interview command'}), 500

def _handle_schedule_interview_action(action_value: Dict[str, Any]) -> Dict[str, Any]:
    """处理安排面试动作
    
    Args:
        action_value (Dict[str, Any]): 动作数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        candidate_id = action_value.get('candidate_id')
        interviewer_id = action_value.get('interviewer_id')
        interview_time = action_value.get('interview_time')
        interview_location = action_value.get('interview_location', '线上面试')
        
        if not all([candidate_id, interviewer_id, interview_time]):
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 异步创建面试日程
        create_interview_schedule_task.delay(
            candidate_id=candidate_id,
            interviewer_id=interviewer_id,
            interview_time=interview_time,
            location=interview_location
        )
        
        logger.info(f"已安排面试日程创建任务，面试者: {candidate.name}")
        
        return jsonify({
            'message': '面试安排任务已提交，稍后将创建面试日程',
            'candidate_id': candidate_id
        })
        
    except Exception as e:
        logger.error(f"处理安排面试动作异常: {e}")
        return jsonify({'error': 'Failed to schedule interview'}), 500

def _handle_reject_candidate_action(action_value: Dict[str, Any]) -> Dict[str, Any]:
    """处理拒绝面试者动作
    
    Args:
        action_value (Dict[str, Any]): 动作数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        candidate_id = action_value.get('candidate_id')
        reason = action_value.get('reason', '不符合岗位要求')
        
        if not candidate_id:
            return jsonify({'error': 'Missing candidate_id'}), 400
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 更新面试者状态
        candidate.update_status('rejected', reason)
        
        # 异步更新多维表格
        from app.tasks.bitable_tasks import update_candidate_info_task
        update_candidate_info_task.delay(
            candidate_id,
            {
                'status': 'rejected',
                'rejection_reason': reason,
                'rejected_at': candidate.updated_at.isoformat()
            }
        )
        
        logger.info(f"已拒绝面试者: {candidate.name}, 原因: {reason}")
        
        return jsonify({
            'message': f'已拒绝面试者 {candidate.name}',
            'candidate_id': candidate_id,
            'reason': reason
        })
        
    except Exception as e:
        logger.error(f"处理拒绝面试者动作异常: {e}")
        return jsonify({'error': 'Failed to reject candidate'}), 500

def _handle_request_more_info_action(action_value: Dict[str, Any]) -> Dict[str, Any]:
    """处理请求更多信息动作
    
    Args:
        action_value (Dict[str, Any]): 动作数据
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        candidate_id = action_value.get('candidate_id')
        info_type = action_value.get('info_type', 'general')
        
        if not candidate_id:
            return jsonify({'error': 'Missing candidate_id'}), 400
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 发送请求更多信息的邮件
        from app.tasks.email_tasks import send_interview_email_task
        send_interview_email_task.delay(
            candidate_id,
            'request_more_info',
            {'info_type': info_type}
        )
        
        logger.info(f"已发送更多信息请求邮件给面试者: {candidate.name}")
        
        return jsonify({
            'message': f'已向 {candidate.name} 发送更多信息请求',
            'candidate_id': candidate_id,
            'info_type': info_type
        })
        
    except Exception as e:
        logger.error(f"处理请求更多信息动作异常: {e}")
        return jsonify({'error': 'Failed to request more info'}), 500

def _send_help_message(sender: Dict[str, Any]) -> Dict[str, Any]:
    """发送帮助消息
    
    Args:
        sender (Dict[str, Any]): 发送者信息
        
    Returns:
        Dict[str, Any]: 响应数据
    """
    try:
        sender_id = sender.get('sender_id', {}).get('user_id')
        if not sender_id:
            return jsonify({'error': 'Invalid sender'}), 400
        
        # 初始化飞书服务
        feishu_service = FeishuService()
        
        help_text = """
🤖 飞书HR机器人帮助

📋 可用指令：
• "我的面试" - 查看您的面试安排
• "待处理" - 查看待处理的面试者
• "帮助" - 显示此帮助信息

💡 功能说明：
• 自动同步多维表格面试者信息
• 自动发送面试邀请邮件
• 智能解析面试者回复
• 一键安排面试日程
• 实时通知面试进展

❓ 如有问题，请联系管理员。
        """
        
        feishu_service.send_text_message(sender_id, help_text)
        
        return jsonify({'message': 'Help message sent'})
        
    except Exception as e:
        logger.error(f"发送帮助消息异常: {e}")
        return jsonify({'error': 'Failed to send help message'}), 500

def _build_interview_list_card(interviews: list) -> Dict[str, Any]:
    """构建面试列表卡片
    
    Args:
        interviews (list): 面试列表
        
    Returns:
        Dict[str, Any]: 卡片内容
    """
    elements = []
    
    for interview in interviews:
        candidate = interview.candidate
        
        # 面试时间格式化
        interview_time = interview.scheduled_time.strftime('%Y-%m-%d %H:%M') if interview.scheduled_time else '待定'
        
        # 状态显示
        status_map = {
            'scheduled': '已安排',
            'in_progress': '进行中',
            'completed': '已完成',
            'cancelled': '已取消'
        }
        status_text = status_map.get(interview.status, interview.status)
        
        element = {
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": f"**{candidate.name}** - {candidate.position}\n时间：{interview_time}\n状态：{status_text}\n地点：{interview.location or '线上'}"
            }
        }
        
        elements.append(element)
        
        # 添加分隔线（除了最后一个）
        if interview != interviews[-1]:
            elements.append({
                "tag": "hr"
            })
    
    return {
        "config": {
            "wide_screen_mode": True
        },
        "elements": [
            {
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": "📅 **您的面试安排**"
                }
            },
            {
                "tag": "hr"
            }
        ] + elements
    }

@webhook_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查接口
    
    Returns:
        Dict[str, Any]: 健康状态
    """
    return jsonify({
        'status': 'healthy',
        'service': 'feishu-hr-bot-webhook',
        'timestamp': datetime.now().isoformat()
    })

@webhook_bp.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({'error': 'Endpoint not found'}), 404

@webhook_bp.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    logger.error(f"Webhook内部错误: {error}")
    return jsonify({'error': 'Internal server error'}), 500