#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多维表格服务模块

提供飞书多维表格的读取、写入、更新等功能。
"""

import json
from typing import Dict, List, Optional, Any
from loguru import logger
from lark_oapi import Client
from lark_oapi.api.bitable.v1 import (
    ListAppTableRecordRequest,
    CreateAppTableRecordRequest, CreateAppTableRecordRequestBody,
    UpdateAppTableRecordRequest, UpdateAppTableRecordRequestBody,
    GetAppTableRecordRequest,
    ListAppTableFieldRequest
)
from app.config import Config

class BitableService:
    """多维表格服务类
    
    封装飞书多维表格的操作，提供统一的数据接口。
    """
    
    def __init__(self):
        """初始化多维表格服务"""
        self.client = Client.builder() \
            .app_id(Config.FEISHU_APP_ID) \
            .app_secret(Config.FEISHU_APP_SECRET) \
            .build()
        
        self.app_token = Config.FEISHU_BITABLE_APP_TOKEN
        self.table_id = Config.FEISHU_BITABLE_TABLE_ID
        
        # 字段映射缓存
        self._field_mapping = None
        
        logger.info("多维表格服务初始化完成")
    
    def get_field_mapping(self) -> Dict[str, str]:
        """获取字段映射关系
        
        Returns:
            Dict[str, str]: 字段名到字段ID的映射
        """
        if self._field_mapping is None:
            self._field_mapping = self._fetch_field_mapping()
        
        return self._field_mapping
    
    def _fetch_field_mapping(self) -> Dict[str, str]:
        """从多维表格获取字段映射
        
        Returns:
            Dict[str, str]: 字段映射
        """
        try:
            request = ListAppTableFieldRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .build()
            
            response = self.client.bitable.v1.app_table_field.list(request)
            
            if response.success():
                field_mapping = {}
                for field in response.data.items:
                    field_mapping[field.field_name] = field.field_id
                
                logger.info(f"获取字段映射成功，共 {len(field_mapping)} 个字段")
                return field_mapping
            else:
                logger.error(f"获取字段映射失败: {response.code} - {response.msg}")
                return {}
                
        except Exception as e:
            logger.error(f"获取字段映射异常: {e}")
            return {}
    
    def get_all_records(self, page_size: int = 100) -> List[Dict[str, Any]]:
        """获取所有记录
        
        Args:
            page_size (int): 每页记录数
            
        Returns:
            List[Dict[str, Any]]: 记录列表
        """
        try:
            all_records = []
            page_token = None
            
            while True:
                request_builder = ListAppTableRecordRequest.builder() \
                    .app_token(self.app_token) \
                    .table_id(self.table_id) \
                    .page_size(page_size)
                
                if page_token:
                    request_builder = request_builder.page_token(page_token)
                
                request = request_builder.build()
                response = self.client.bitable.v1.app_table_record.list(request)
                
                if response.success():
                    records = response.data.items
                    for record in records:
                        parsed_record = self._parse_record(record)
                        if parsed_record:
                            all_records.append(parsed_record)
                    
                    # 检查是否有下一页
                    if response.data.has_more:
                        page_token = response.data.page_token
                    else:
                        break
                else:
                    logger.error(f"获取记录失败: {response.code} - {response.msg}")
                    break
            
            logger.info(f"获取记录成功，共 {len(all_records)} 条")
            return all_records
            
        except Exception as e:
            logger.error(f"获取记录异常: {e}")
            return []
    
    def get_record_by_id(self, record_id: str) -> Optional[Dict[str, Any]]:
        """根据记录ID获取记录
        
        Args:
            record_id (str): 记录ID
            
        Returns:
            Optional[Dict[str, Any]]: 记录信息或None
        """
        try:
            request = GetAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .record_id(record_id) \
                .build()
            
            response = self.client.bitable.v1.app_table_record.get(request)
            
            if response.success():
                return self._parse_record(response.data.record)
            else:
                logger.error(f"获取记录失败: {response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"获取记录异常: {e}")
            return None
    
    def create_record(self, fields: Dict[str, Any]) -> Optional[str]:
        """创建新记录
        
        Args:
            fields (Dict[str, Any]): 字段数据
            
        Returns:
            Optional[str]: 新记录的ID或None
        """
        try:
            # 转换字段名为字段ID
            field_mapping = self.get_field_mapping()
            converted_fields = {}
            
            for field_name, value in fields.items():
                field_id = field_mapping.get(field_name)
                if field_id:
                    converted_fields[field_id] = self._convert_field_value(value)
                else:
                    logger.warning(f"未找到字段映射: {field_name}")
            
            request = CreateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .request_body(CreateAppTableRecordRequestBody.builder()
                    .fields(converted_fields)
                    .build()) \
                .build()
            
            response = self.client.bitable.v1.app_table_record.create(request)
            
            if response.success():
                record_id = response.data.record.record_id
                logger.info(f"创建记录成功，记录ID: {record_id}")
                return record_id
            else:
                logger.error(f"创建记录失败: {response.code} - {response.msg}")
                return None
                
        except Exception as e:
            logger.error(f"创建记录异常: {e}")
            return None
    
    def update_record(self, record_id: str, fields: Dict[str, Any]) -> bool:
        """更新记录
        
        Args:
            record_id (str): 记录ID
            fields (Dict[str, Any]): 要更新的字段数据
            
        Returns:
            bool: 更新是否成功
        """
        try:
            # 转换字段名为字段ID
            field_mapping = self.get_field_mapping()
            converted_fields = {}
            
            for field_name, value in fields.items():
                field_id = field_mapping.get(field_name)
                if field_id:
                    converted_fields[field_id] = self._convert_field_value(value)
                else:
                    logger.warning(f"未找到字段映射: {field_name}")
            
            request = UpdateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(self.table_id) \
                .record_id(record_id) \
                .request_body(UpdateAppTableRecordRequestBody.builder()
                    .fields(converted_fields)
                    .build()) \
                .build()
            
            response = self.client.bitable.v1.app_table_record.update(request)
            
            if response.success():
                logger.info(f"更新记录成功，记录ID: {record_id}")
                return True
            else:
                logger.error(f"更新记录失败: {response.code} - {response.msg}")
                return False
                
        except Exception as e:
            logger.error(f"更新记录异常: {e}")
            return False
    
    def get_new_candidates(self, status_field: str = "状态", 
                          target_status: str = "待处理") -> List[Dict[str, Any]]:
        """获取新的面试者记录
        
        Args:
            status_field (str): 状态字段名
            target_status (str): 目标状态值
            
        Returns:
            List[Dict[str, Any]]: 新面试者记录列表
        """
        try:
            all_records = self.get_all_records()
            new_candidates = []
            
            for record in all_records:
                if record.get(status_field) == target_status:
                    new_candidates.append(record)
            
            logger.info(f"找到 {len(new_candidates)} 个新面试者")
            return new_candidates
            
        except Exception as e:
            logger.error(f"获取新面试者异常: {e}")
            return []
    
    def update_candidate_status(self, record_id: str, status: str, 
                               additional_fields: Dict[str, Any] = None) -> bool:
        """更新面试者状态
        
        Args:
            record_id (str): 记录ID
            status (str): 新状态
            additional_fields (Dict[str, Any], optional): 其他要更新的字段
            
        Returns:
            bool: 更新是否成功
        """
        fields_to_update = {"状态": status}
        
        if additional_fields:
            fields_to_update.update(additional_fields)
        
        return self.update_record(record_id, fields_to_update)
    
    def update_candidate_reply_info(self, record_id: str, reply_info: Dict[str, Any]) -> bool:
        """更新面试者回复信息
        
        Args:
            record_id (str): 记录ID
            reply_info (Dict[str, Any]): 回复信息
            
        Returns:
            bool: 更新是否成功
        """
        fields_to_update = {"状态": "已回复"}
        
        # 映射回复信息到表格字段
        field_mapping = {
            'expected_salary': '期望薪资',
            'earliest_start_date': '最早到岗时间',
            'current_company': '当前公司',
            'work_experience': '工作年限',
            'additional_info': '其他信息'
        }
        
        for key, field_name in field_mapping.items():
            if key in reply_info and reply_info[key]:
                fields_to_update[field_name] = reply_info[key]
        
        return self.update_record(record_id, fields_to_update)
    
    def _parse_record(self, record) -> Optional[Dict[str, Any]]:
        """解析记录数据
        
        Args:
            record: 原始记录对象
            
        Returns:
            Optional[Dict[str, Any]]: 解析后的记录数据
        """
        try:
            # 获取字段映射的反向映射
            field_mapping = self.get_field_mapping()
            id_to_name = {v: k for k, v in field_mapping.items()}
            
            parsed_data = {
                'record_id': record.record_id,
                'created_time': record.created_time,
                'last_modified_time': record.last_modified_time
            }
            
            # 解析字段数据
            for field_id, field_value in record.fields.items():
                field_name = id_to_name.get(field_id, field_id)
                parsed_data[field_name] = self._parse_field_value(field_value)
            
            return parsed_data
            
        except Exception as e:
            logger.error(f"解析记录异常: {e}")
            return None
    
    def _parse_field_value(self, field_value) -> Any:
        """解析字段值
        
        Args:
            field_value: 原始字段值
            
        Returns:
            Any: 解析后的字段值
        """
        try:
            if hasattr(field_value, 'text'):
                return field_value.text
            elif hasattr(field_value, 'number'):
                return field_value.number
            elif hasattr(field_value, 'options'):
                return [option.text for option in field_value.options]
            elif hasattr(field_value, 'url'):
                return field_value.url
            elif hasattr(field_value, 'email'):
                return field_value.email
            elif hasattr(field_value, 'phone'):
                return field_value.phone
            elif hasattr(field_value, 'date'):
                return field_value.date
            elif hasattr(field_value, 'datetime'):
                return field_value.datetime
            else:
                return str(field_value)
                
        except Exception as e:
            logger.error(f"解析字段值异常: {e}")
            return None
    
    def _convert_field_value(self, value: Any) -> Any:
        """转换字段值为多维表格格式
        
        Args:
            value: 原始值
            
        Returns:
            Any: 转换后的值
        """
        if isinstance(value, str):
            return {"text": value}
        elif isinstance(value, (int, float)):
            return {"number": value}
        elif isinstance(value, list):
            return {"options": [{"text": str(item)} for item in value]}
        elif isinstance(value, dict):
            return value
        else:
            return {"text": str(value)}
    
    @staticmethod
    def get_instance():
        """获取多维表格服务单例
        
        Returns:
            BitableService: 多维表格服务实例
        """
        if not hasattr(BitableService, '_instance'):
            BitableService._instance = BitableService()
        return BitableService._instance