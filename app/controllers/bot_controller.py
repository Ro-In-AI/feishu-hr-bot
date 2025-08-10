#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
机器人控制器

处理HR机器人的管理界面和API接口。
"""

from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from typing import Dict, Any, List, Optional
from loguru import logger
from datetime import datetime, timedelta
import json

from app.config import Config
from app.models import Candidate, Interview, db
from app.services import FeishuService, EmailService, BitableService, SchedulerService
from app.tasks.email_tasks import send_interview_email_task, check_email_replies_task
from app.tasks.notification_tasks import send_interview_notification_task
from app.tasks.scheduler_tasks import create_interview_schedule_task
from app.tasks.bitable_tasks import sync_candidates_task, update_candidate_info_task
from app.utils import Validators

# 创建蓝图
bot_bp = Blueprint('bot', __name__, url_prefix='/bot')

@bot_bp.route('/', methods=['GET'])
def dashboard():
    """管理面板首页
    
    Returns:
        str: 渲染的HTML页面
    """
    try:
        # 获取统计数据
        stats = _get_dashboard_stats()
        
        # 获取最近的面试者
        recent_candidates = Candidate.query.order_by(
            Candidate.created_at.desc()
        ).limit(10).all()
        
        # 获取即将到来的面试
        upcoming_interviews = Interview.get_upcoming_interviews(limit=10)
        
        return render_template(
            'dashboard.html',
            stats=stats,
            recent_candidates=recent_candidates,
            upcoming_interviews=upcoming_interviews
        )
        
    except Exception as e:
        logger.error(f"加载管理面板异常: {e}")
        flash('加载管理面板失败，请稍后重试', 'error')
        return render_template('error.html', error=str(e))

@bot_bp.route('/candidates', methods=['GET'])
def candidates_list():
    """面试者列表页面
    
    Returns:
        str: 渲染的HTML页面
    """
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status')
        position = request.args.get('position')
        search = request.args.get('search')
        
        # 构建查询
        query = Candidate.query
        
        if status:
            query = query.filter(Candidate.status == status)
        
        if position:
            query = query.filter(Candidate.position.contains(position))
        
        if search:
            query = query.filter(
                db.or_(
                    Candidate.name.contains(search),
                    Candidate.email.contains(search),
                    Candidate.phone.contains(search)
                )
            )
        
        # 分页查询
        pagination = query.order_by(
            Candidate.created_at.desc()
        ).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        candidates = pagination.items
        
        # 获取筛选选项
        statuses = db.session.query(Candidate.status).distinct().all()
        positions = db.session.query(Candidate.position).distinct().all()
        
        return render_template(
            'candidates.html',
            candidates=candidates,
            pagination=pagination,
            statuses=[s[0] for s in statuses if s[0]],
            positions=[p[0] for p in positions if p[0]],
            current_status=status,
            current_position=position,
            current_search=search
        )
        
    except Exception as e:
        logger.error(f"加载面试者列表异常: {e}")
        flash('加载面试者列表失败，请稍后重试', 'error')
        return render_template('error.html', error=str(e))

@bot_bp.route('/candidates/<int:candidate_id>', methods=['GET'])
def candidate_detail(candidate_id: int):
    """面试者详情页面
    
    Args:
        candidate_id (int): 面试者ID
        
    Returns:
        str: 渲染的HTML页面
    """
    try:
        candidate = Candidate.query.get_or_404(candidate_id)
        
        # 获取面试历史
        interviews = Interview.query.filter_by(
            candidate_id=candidate_id
        ).order_by(Interview.created_at.desc()).all()
        
        return render_template(
            'candidate_detail.html',
            candidate=candidate,
            interviews=interviews
        )
        
    except Exception as e:
        logger.error(f"加载面试者详情异常: {e}")
        flash('加载面试者详情失败，请稍后重试', 'error')
        return redirect(url_for('bot.candidates_list'))

@bot_bp.route('/interviews', methods=['GET'])
def interviews_list():
    """面试列表页面
    
    Returns:
        str: 渲染的HTML页面
    """
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        status = request.args.get('status')
        interviewer = request.args.get('interviewer')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # 构建查询
        query = Interview.query.join(Candidate)
        
        if status:
            query = query.filter(Interview.status == status)
        
        if interviewer:
            query = query.filter(Interview.interviewer_id == interviewer)
        
        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
                query = query.filter(Interview.scheduled_time >= date_from_obj)
            except ValueError:
                flash('日期格式错误', 'warning')
        
        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
                query = query.filter(Interview.scheduled_time < date_to_obj)
            except ValueError:
                flash('日期格式错误', 'warning')
        
        # 分页查询
        pagination = query.order_by(
            Interview.scheduled_time.desc()
        ).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        interviews = pagination.items
        
        # 获取筛选选项
        statuses = db.session.query(Interview.status).distinct().all()
        interviewers = db.session.query(Interview.interviewer_id).distinct().all()
        
        return render_template(
            'interviews.html',
            interviews=interviews,
            pagination=pagination,
            statuses=[s[0] for s in statuses if s[0]],
            interviewers=[i[0] for i in interviewers if i[0]],
            current_status=status,
            current_interviewer=interviewer,
            current_date_from=date_from,
            current_date_to=date_to
        )
        
    except Exception as e:
        logger.error(f"加载面试列表异常: {e}")
        flash('加载面试列表失败，请稍后重试', 'error')
        return render_template('error.html', error=str(e))

# API接口

@bot_bp.route('/api/candidates', methods=['GET'])
def api_get_candidates():
    """获取面试者列表API
    
    Returns:
        Dict[str, Any]: 面试者列表数据
    """
    try:
        # 获取查询参数
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        status = request.args.get('status')
        position = request.args.get('position')
        search = request.args.get('search')
        
        # 验证分页参数
        if not Validators.validate_pagination_params(page, per_page):
            return jsonify({'error': 'Invalid pagination parameters'}), 400
        
        # 构建查询
        query = Candidate.query
        
        if status:
            query = query.filter(Candidate.status == status)
        
        if position:
            query = query.filter(Candidate.position.contains(position))
        
        if search:
            query = query.filter(
                db.or_(
                    Candidate.name.contains(search),
                    Candidate.email.contains(search),
                    Candidate.phone.contains(search)
                )
            )
        
        # 分页查询
        pagination = query.order_by(
            Candidate.created_at.desc()
        ).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        candidates = [candidate.to_dict() for candidate in pagination.items]
        
        return jsonify({
            'success': True,
            'data': candidates,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_prev': pagination.has_prev,
                'has_next': pagination.has_next
            }
        })
        
    except Exception as e:
        logger.error(f"获取面试者列表API异常: {e}")
        return jsonify({'error': 'Failed to get candidates'}), 500

@bot_bp.route('/api/candidates/<int:candidate_id>', methods=['GET'])
def api_get_candidate(candidate_id: int):
    """获取面试者详情API
    
    Args:
        candidate_id (int): 面试者ID
        
    Returns:
        Dict[str, Any]: 面试者详情数据
    """
    try:
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 获取面试历史
        interviews = Interview.query.filter_by(
            candidate_id=candidate_id
        ).order_by(Interview.created_at.desc()).all()
        
        candidate_data = candidate.to_dict()
        candidate_data['interviews'] = [interview.to_dict() for interview in interviews]
        
        return jsonify({
            'success': True,
            'data': candidate_data
        })
        
    except Exception as e:
        logger.error(f"获取面试者详情API异常: {e}")
        return jsonify({'error': 'Failed to get candidate'}), 500

@bot_bp.route('/api/candidates/<int:candidate_id>/send_email', methods=['POST'])
def api_send_candidate_email(candidate_id: int):
    """发送面试邮件API
    
    Args:
        candidate_id (int): 面试者ID
        
    Returns:
        Dict[str, Any]: 发送结果
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Missing request data'}), 400
        
        email_type = data.get('email_type', 'interview_invitation')
        template_data = data.get('template_data', {})
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        if not candidate.email:
            return jsonify({'error': 'Candidate has no email'}), 400
        
        # 异步发送邮件
        task = send_interview_email_task.delay(
            candidate_id,
            email_type,
            template_data
        )
        
        logger.info(f"已安排邮件发送任务，面试者: {candidate.name}, 任务ID: {task.id}")
        
        return jsonify({
            'success': True,
            'message': '邮件发送任务已提交',
            'task_id': task.id,
            'candidate_id': candidate_id
        })
        
    except Exception as e:
        logger.error(f"发送面试邮件API异常: {e}")
        return jsonify({'error': 'Failed to send email'}), 500

@bot_bp.route('/api/candidates/<int:candidate_id>/schedule_interview', methods=['POST'])
def api_schedule_interview(candidate_id: int):
    """安排面试API
    
    Args:
        candidate_id (int): 面试者ID
        
    Returns:
        Dict[str, Any]: 安排结果
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Missing request data'}), 400
        
        # 验证必需参数
        required_fields = ['interviewer_id', 'interview_time']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing {field}'}), 400
        
        interviewer_id = data['interviewer_id']
        interview_time = data['interview_time']
        location = data.get('location', '线上面试')
        notes = data.get('notes', '')
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 验证面试时间格式
        try:
            datetime.fromisoformat(interview_time.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'error': 'Invalid interview_time format'}), 400
        
        # 异步创建面试日程
        task = create_interview_schedule_task.delay(
            candidate_id=candidate_id,
            interviewer_id=interviewer_id,
            interview_time=interview_time,
            location=location,
            notes=notes
        )
        
        logger.info(f"已安排面试日程创建任务，面试者: {candidate.name}, 任务ID: {task.id}")
        
        return jsonify({
            'success': True,
            'message': '面试安排任务已提交',
            'task_id': task.id,
            'candidate_id': candidate_id
        })
        
    except Exception as e:
        logger.error(f"安排面试API异常: {e}")
        return jsonify({'error': 'Failed to schedule interview'}), 500

@bot_bp.route('/api/candidates/<int:candidate_id>/update_status', methods=['PUT'])
def api_update_candidate_status(candidate_id: int):
    """更新面试者状态API
    
    Args:
        candidate_id (int): 面试者ID
        
    Returns:
        Dict[str, Any]: 更新结果
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Missing request data'}), 400
        
        new_status = data.get('status')
        notes = data.get('notes', '')
        
        if not new_status:
            return jsonify({'error': 'Missing status'}), 400
        
        # 验证面试者存在
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            return jsonify({'error': 'Candidate not found'}), 404
        
        # 更新状态
        old_status = candidate.status
        candidate.update_status(new_status, notes)
        
        # 异步更新多维表格
        update_candidate_info_task.delay(
            candidate_id,
            {
                'status': new_status,
                'status_notes': notes,
                'status_updated_at': candidate.updated_at.isoformat()
            }
        )
        
        logger.info(f"已更新面试者状态，{candidate.name}: {old_status} -> {new_status}")
        
        return jsonify({
            'success': True,
            'message': '状态更新成功',
            'candidate_id': candidate_id,
            'old_status': old_status,
            'new_status': new_status
        })
        
    except Exception as e:
        logger.error(f"更新面试者状态API异常: {e}")
        return jsonify({'error': 'Failed to update status'}), 500

@bot_bp.route('/api/sync/candidates', methods=['POST'])
def api_sync_candidates():
    """同步面试者数据API
    
    Returns:
        Dict[str, Any]: 同步结果
    """
    try:
        # 异步执行同步任务
        task = sync_candidates_task.delay()
        
        logger.info(f"已启动面试者数据同步任务，任务ID: {task.id}")
        
        return jsonify({
            'success': True,
            'message': '数据同步任务已启动',
            'task_id': task.id
        })
        
    except Exception as e:
        logger.error(f"同步面试者数据API异常: {e}")
        return jsonify({'error': 'Failed to sync candidates'}), 500

@bot_bp.route('/api/sync/emails', methods=['POST'])
def api_check_emails():
    """检查邮件回复API
    
    Returns:
        Dict[str, Any]: 检查结果
    """
    try:
        # 异步执行邮件检查任务
        task = check_email_replies_task.delay()
        
        logger.info(f"已启动邮件回复检查任务，任务ID: {task.id}")
        
        return jsonify({
            'success': True,
            'message': '邮件检查任务已启动',
            'task_id': task.id
        })
        
    except Exception as e:
        logger.error(f"检查邮件回复API异常: {e}")
        return jsonify({'error': 'Failed to check emails'}), 500

@bot_bp.route('/api/stats', methods=['GET'])
def api_get_stats():
    """获取统计数据API
    
    Returns:
        Dict[str, Any]: 统计数据
    """
    try:
        stats = _get_dashboard_stats()
        
        return jsonify({
            'success': True,
            'data': stats
        })
        
    except Exception as e:
        logger.error(f"获取统计数据API异常: {e}")
        return jsonify({'error': 'Failed to get stats'}), 500

def _get_dashboard_stats() -> Dict[str, Any]:
    """获取管理面板统计数据
    
    Returns:
        Dict[str, Any]: 统计数据
    """
    try:
        # 基础统计
        total_candidates = Candidate.query.count()
        total_interviews = Interview.query.count()
        
        # 状态统计
        pending_candidates = Candidate.query.filter_by(status='pending_interview').count()
        scheduled_interviews = Interview.query.filter_by(status='scheduled').count()
        completed_interviews = Interview.query.filter_by(status='completed').count()
        
        # 今日统计
        today = datetime.now().date()
        today_candidates = Candidate.query.filter(
            db.func.date(Candidate.created_at) == today
        ).count()
        
        today_interviews = Interview.query.filter(
            db.func.date(Interview.scheduled_time) == today
        ).count()
        
        # 本周统计
        week_start = datetime.now().date() - timedelta(days=datetime.now().weekday())
        week_candidates = Candidate.query.filter(
            Candidate.created_at >= week_start
        ).count()
        
        # 邮件统计
        email_sent_count = Candidate.query.filter_by(email_sent=True).count()
        email_replied_count = Candidate.query.filter_by(email_replied=True).count()
        
        return {
            'total_candidates': total_candidates,
            'total_interviews': total_interviews,
            'pending_candidates': pending_candidates,
            'scheduled_interviews': scheduled_interviews,
            'completed_interviews': completed_interviews,
            'today_candidates': today_candidates,
            'today_interviews': today_interviews,
            'week_candidates': week_candidates,
            'email_sent_count': email_sent_count,
            'email_replied_count': email_replied_count,
            'email_reply_rate': round(email_replied_count / max(email_sent_count, 1) * 100, 2)
        }
        
    except Exception as e:
        logger.error(f"获取统计数据异常: {e}")
        return {}

@bot_bp.errorhandler(404)
def not_found(error):
    """404错误处理"""
    if request.path.startswith('/bot/api/'):
        return jsonify({'error': 'API endpoint not found'}), 404
    else:
        return render_template('404.html'), 404

@bot_bp.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    logger.error(f"Bot控制器内部错误: {error}")
    if request.path.startswith('/bot/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    else:
        return render_template('500.html'), 500