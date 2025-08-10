#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多维表格相关后台任务

处理多维表格数据同步的异步任务。
"""

from celery import Celery
from typing import Dict, Any, Optional, List
from loguru import logger
from datetime import datetime, timedelta

from app.config import Config
from app.models import Candidate, Interview, db
from app.services import BitableService
from app.tasks.email_tasks import send_interview_email_task

# 初始化Celery
celery = Celery('feishu_hr_bot')
celery.config_from_object(Config)

@celery.task(bind=True, max_retries=3)
def sync_candidates_task(self) -> Dict[str, Any]:
    """同步面试者数据任务
    
    从多维表格同步新的面试者数据到本地数据库。
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始同步面试者数据")
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        # 获取新的面试者记录
        new_records = bitable_service.get_new_candidate_records()
        
        new_candidates_count = 0
        updated_candidates_count = 0
        email_tasks_count = 0
        
        for record in new_records:
            try:
                # 检查面试者是否已存在
                existing_candidate = None
                if record.get('feishu_record_id'):
                    existing_candidate = Candidate.query.filter_by(
                        feishu_record_id=record['feishu_record_id']
                    ).first()
                
                if not existing_candidate and record.get('email'):
                    existing_candidate = Candidate.query.filter_by(
                        email=record['email']
                    ).first()
                
                if existing_candidate:
                    # 更新现有面试者
                    updated = False
                    for key, value in record.items():
                        if hasattr(existing_candidate, key) and getattr(existing_candidate, key) != value:
                            setattr(existing_candidate, key, value)
                            updated = True
                    
                    if updated:
                        existing_candidate.updated_at = datetime.now()
                        updated_candidates_count += 1
                        logger.info(f"更新面试者: {existing_candidate.name}")
                else:
                    # 创建新面试者
                    candidate = Candidate.create_from_feishu_record(record)
                    if candidate:
                        new_candidates_count += 1
                        logger.info(f"新增面试者: {candidate.name}")
                        
                        # 如果面试者有邮箱且未发送过邮件，安排发送邮件任务
                        if candidate.email and not candidate.email_sent:
                            try:
                                send_interview_email_task.delay(
                                    candidate.id,
                                    'interview_invitation'
                                )
                                email_tasks_count += 1
                                logger.info(f"已安排邮件发送任务: {candidate.name}")
                            except Exception as e:
                                logger.error(f"安排邮件发送任务失败: {e}")
                
            except Exception as e:
                logger.error(f"处理面试者记录失败: {e}, 记录: {record}")
                continue
        
        # 提交数据库更改
        if new_candidates_count > 0 or updated_candidates_count > 0:
            db.session.commit()
        
        logger.info(f"面试者数据同步完成，新增: {new_candidates_count}, 更新: {updated_candidates_count}, 邮件任务: {email_tasks_count}")
        
        return {
            'success': True,
            'total_records': len(new_records),
            'new_candidates': new_candidates_count,
            'updated_candidates': updated_candidates_count,
            'email_tasks': email_tasks_count
        }
        
    except Exception as e:
        logger.error(f"同步面试者数据异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"数据同步失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=60 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e)
        }

@celery.task(bind=True, max_retries=2)
def update_candidate_info_task(self, candidate_id: int, update_data: Dict[str, Any]) -> Dict[str, Any]:
    """更新面试者信息任务
    
    Args:
        candidate_id (int): 面试者ID
        update_data (Dict[str, Any]): 更新数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始更新面试者信息，面试者ID: {candidate_id}")
        
        # 获取面试者信息
        candidate = Candidate.query.get(candidate_id)
        if not candidate:
            raise ValueError(f"未找到面试者，ID: {candidate_id}")
        
        if not candidate.feishu_record_id:
            raise ValueError(f"面试者缺少飞书记录ID，ID: {candidate_id}")
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        # 更新多维表格记录
        result = bitable_service.update_record(
            candidate.feishu_record_id,
            update_data
        )
        
        if result['success']:
            # 同步更新本地数据库
            for key, value in update_data.items():
                if hasattr(candidate, key):
                    setattr(candidate, key, value)
            
            candidate.updated_at = datetime.now()
            db.session.commit()
            
            logger.info(f"面试者信息更新成功: {candidate.name}")
            
            return {
                'success': True,
                'message': '面试者信息更新成功',
                'candidate_id': candidate_id,
                'updated_fields': list(update_data.keys())
            }
        else:
            raise Exception(f"更新多维表格失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"更新面试者信息异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"信息更新失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'candidate_id': candidate_id
        }

@celery.task(bind=True, max_retries=2)
def update_interview_result_task(self, interview_id: int, result_data: Dict[str, Any]) -> Dict[str, Any]:
    """更新面试结果任务
    
    Args:
        interview_id (int): 面试ID
        result_data (Dict[str, Any]): 结果数据
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始更新面试结果，面试ID: {interview_id}")
        
        # 获取面试信息
        interview = Interview.query.get(interview_id)
        if not interview:
            raise ValueError(f"未找到面试，ID: {interview_id}")
        
        candidate = interview.candidate
        if not candidate or not candidate.feishu_record_id:
            raise ValueError(f"面试关联的面试者不存在或缺少飞书记录ID，面试ID: {interview_id}")
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        # 准备更新数据
        update_data = {
            'interview_status': interview.status,
            'interview_result': result_data.get('result'),
            'interview_feedback': result_data.get('feedback'),
            'interview_rating': result_data.get('rating'),
            'interview_recommendation': result_data.get('recommendation'),
            'interview_completed_at': datetime.now().isoformat()
        }
        
        # 移除空值
        update_data = {k: v for k, v in update_data.items() if v is not None}
        
        # 更新多维表格记录
        result = bitable_service.update_interview_result(
            candidate.feishu_record_id,
            update_data
        )
        
        if result['success']:
            logger.info(f"面试结果更新成功，面试ID: {interview_id}")
            
            return {
                'success': True,
                'message': '面试结果更新成功',
                'interview_id': interview_id,
                'candidate_id': candidate.id,
                'updated_fields': list(update_data.keys())
            }
        else:
            raise Exception(f"更新多维表格失败: {result.get('error', '未知错误')}")
            
    except Exception as e:
        logger.error(f"更新面试结果异常: {e}")
        
        # 重试机制
        if self.request.retries < self.max_retries:
            logger.info(f"结果更新失败，准备重试 ({self.request.retries + 1}/{self.max_retries})")
            raise self.retry(countdown=30 * (self.request.retries + 1))
        
        return {
            'success': False,
            'error': str(e),
            'interview_id': interview_id
        }

@celery.task
def batch_sync_candidates_task(record_ids: List[str]) -> Dict[str, Any]:
    """批量同步面试者任务
    
    Args:
        record_ids (List[str]): 记录ID列表
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始批量同步面试者，共 {len(record_ids)} 个记录")
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        success_count = 0
        failed_count = 0
        
        for record_id in record_ids:
            try:
                # 获取记录详情
                record = bitable_service.get_record(record_id)
                if not record:
                    logger.warning(f"未找到记录: {record_id}")
                    failed_count += 1
                    continue
                
                # 检查面试者是否已存在
                existing_candidate = Candidate.query.filter_by(
                    feishu_record_id=record_id
                ).first()
                
                if existing_candidate:
                    # 更新现有面试者
                    for key, value in record.items():
                        if hasattr(existing_candidate, key):
                            setattr(existing_candidate, key, value)
                    existing_candidate.updated_at = datetime.now()
                else:
                    # 创建新面试者
                    candidate = Candidate.create_from_feishu_record(record)
                    if not candidate:
                        failed_count += 1
                        continue
                
                success_count += 1
                
            except Exception as e:
                logger.error(f"同步记录失败，记录ID: {record_id}, 错误: {e}")
                failed_count += 1
                continue
        
        # 提交数据库更改
        if success_count > 0:
            db.session.commit()
        
        logger.info(f"批量同步完成，成功: {success_count}, 失败: {failed_count}")
        
        return {
            'success': True,
            'total': len(record_ids),
            'success_count': success_count,
            'failed_count': failed_count
        }
        
    except Exception as e:
        logger.error(f"批量同步面试者异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def sync_interview_status_task() -> Dict[str, Any]:
    """同步面试状态任务
    
    将本地面试状态同步到多维表格。
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始同步面试状态")
        
        # 获取需要同步的面试
        # 查找最近24小时内状态有变化的面试
        yesterday = datetime.now() - timedelta(days=1)
        interviews_to_sync = Interview.query.filter(
            Interview.updated_at >= yesterday
        ).all()
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        success_count = 0
        failed_count = 0
        
        for interview in interviews_to_sync:
            try:
                candidate = interview.candidate
                if not candidate or not candidate.feishu_record_id:
                    continue
                
                # 准备同步数据
                sync_data = {
                    'interview_status': interview.status,
                    'candidate_status': candidate.status
                }
                
                # 如果面试已完成，同步结果
                if interview.status == 'completed':
                    sync_data.update({
                        'interview_result': interview.result,
                        'interview_feedback': interview.feedback,
                        'interview_rating': interview.rating,
                        'interview_recommendation': interview.recommendation
                    })
                
                # 更新多维表格
                result = bitable_service.update_record(
                    candidate.feishu_record_id,
                    sync_data
                )
                
                if result['success']:
                    success_count += 1
                else:
                    failed_count += 1
                    logger.error(f"同步面试状态失败，面试ID: {interview.id}, 错误: {result.get('error')}")
                
            except Exception as e:
                logger.error(f"同步面试状态异常，面试ID: {interview.id}, 错误: {e}")
                failed_count += 1
                continue
        
        logger.info(f"面试状态同步完成，成功: {success_count}, 失败: {failed_count}")
        
        return {
            'success': True,
            'total_interviews': len(interviews_to_sync),
            'success_count': success_count,
            'failed_count': failed_count
        }
        
    except Exception as e:
        logger.error(f"同步面试状态异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def cleanup_sync_errors_task() -> Dict[str, Any]:
    """清理同步错误任务
    
    清理同步过程中产生的错误数据。
    
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info("开始清理同步错误")
        
        # 查找没有飞书记录ID的面试者（可能是同步错误）
        candidates_without_record_id = Candidate.query.filter(
            Candidate.feishu_record_id.is_(None)
        ).all()
        
        # 初始化多维表格服务
        bitable_service = BitableService()
        
        fixed_count = 0
        removed_count = 0
        
        for candidate in candidates_without_record_id:
            try:
                # 尝试通过邮箱在多维表格中查找对应记录
                if candidate.email:
                    records = bitable_service.search_records_by_email(candidate.email)
                    if records:
                        # 找到对应记录，更新飞书记录ID
                        candidate.feishu_record_id = records[0]['record_id']
                        fixed_count += 1
                        continue
                
                # 如果是很久之前创建的且没有关联记录，可能需要删除
                if candidate.created_at < datetime.now() - timedelta(days=7):
                    # 检查是否有关联的面试
                    if not candidate.interviews:
                        db.session.delete(candidate)
                        removed_count += 1
                
            except Exception as e:
                logger.error(f"清理面试者错误，ID: {candidate.id}, 错误: {e}")
                continue
        
        # 提交数据库更改
        if fixed_count > 0 or removed_count > 0:
            db.session.commit()
        
        logger.info(f"同步错误清理完成，修复: {fixed_count}, 删除: {removed_count}")
        
        return {
            'success': True,
            'total_candidates': len(candidates_without_record_id),
            'fixed_count': fixed_count,
            'removed_count': removed_count
        }
        
    except Exception as e:
        logger.error(f"清理同步错误异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }

@celery.task
def export_candidates_data_task(export_format: str = 'excel') -> Dict[str, Any]:
    """导出面试者数据任务
    
    Args:
        export_format (str): 导出格式
        
    Returns:
        Dict[str, Any]: 任务执行结果
    """
    try:
        logger.info(f"开始导出面试者数据，格式: {export_format}")
        
        # 获取所有面试者数据
        candidates = Candidate.query.all()
        
        export_data = []
        for candidate in candidates:
            candidate_data = candidate.to_dict()
            
            # 添加面试信息
            interviews = Interview.query.filter_by(candidate_id=candidate.id).all()
            candidate_data['interview_count'] = len(interviews)
            
            if interviews:
                latest_interview = max(interviews, key=lambda x: x.created_at)
                candidate_data['latest_interview_status'] = latest_interview.status
                candidate_data['latest_interview_time'] = latest_interview.scheduled_time.isoformat() if latest_interview.scheduled_time else None
            
            export_data.append(candidate_data)
        
        # 根据格式导出
        if export_format == 'excel':
            import pandas as pd
            df = pd.DataFrame(export_data)
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"candidates_export_{timestamp}.xlsx"
            filepath = f"/tmp/{filename}"
            
            # 导出到Excel
            df.to_excel(filepath, index=False)
            
            logger.info(f"面试者数据导出成功，文件: {filepath}")
            
            return {
                'success': True,
                'message': '数据导出成功',
                'filename': filename,
                'filepath': filepath,
                'total_records': len(export_data),
                'format': export_format
            }
        else:
            raise ValueError(f"不支持的导出格式: {export_format}")
            
    except Exception as e:
        logger.error(f"导出面试者数据异常: {e}")
        return {
            'success': False,
            'error': str(e)
        }