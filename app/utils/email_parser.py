#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
邮件解析工具类

提供邮件内容解析、格式化等功能。
"""

import re
from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger

class EmailParser:
    """邮件解析器
    
    负责解析邮件内容，提取关键信息。
    """
    
    def __init__(self):
        """初始化邮件解析器"""
        # 定义各种正则表达式模式
        self.patterns = {
            'salary': [
                r'期望薪资[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
                r'薪资期望[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
                r'薪水[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
                r'工资[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
                r'([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)\s*[/月每月]'
            ],
            'start_date': [
                r'最[早快]到岗时间[：:]*\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)',
                r'到岗时间[：:]*\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)',
                r'入职时间[：:]*\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)',
                r'可以[在于]?\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)\s*[开始到岗入职]',
                r'([0-9]{1,2}[个]?[月周天日]后?)\s*可以[开始到岗入职]'
            ],
            'company': [
                r'当前公司[：:]*\s*([^\n\r，。；;,]+)',
                r'现在[在的]?公司[：:]*\s*([^\n\r，。；;,]+)',
                r'目前[在的]?公司[：:]*\s*([^\n\r，。；;,]+)',
                r'就职[于在]?[：:]*\s*([^\n\r，。；;,]+)',
                r'工作[于在]?[：:]*\s*([^\n\r，。；;,]+)公司'
            ],
            'experience': [
                r'工作年限[：:]*\s*([0-9]+(?:\.[0-9]+)?)\s*年',
                r'工作经验[：:]*\s*([0-9]+(?:\.[0-9]+)?)\s*年',
                r'从业[：:]*\s*([0-9]+(?:\.[0-9]+)?)\s*年',
                r'([0-9]+(?:\.[0-9]+)?)\s*年\s*[工作从业]经验'
            ],
            'phone': [
                r'电话[：:]*\s*([0-9]{11})',
                r'手机[：:]*\s*([0-9]{11})',
                r'联系方式[：:]*\s*([0-9]{11})',
                r'([0-9]{11})'
            ],
            'email': [
                r'邮箱[：:]*\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
            ]
        }
        
        logger.info("邮件解析器初始化完成")
    
    def parse_candidate_reply(self, email_content: str) -> Dict[str, Any]:
        """解析面试者邮件回复
        
        Args:
            email_content (str): 邮件内容
            
        Returns:
            Dict[str, Any]: 解析出的信息
        """
        result = {}
        
        try:
            # 清理邮件内容
            cleaned_content = self._clean_email_content(email_content)
            
            # 提取期望薪资
            salary = self._extract_salary(cleaned_content)
            if salary:
                result['expected_salary'] = salary
            
            # 提取到岗时间
            start_date = self._extract_start_date(cleaned_content)
            if start_date:
                result['earliest_start_date'] = start_date
            
            # 提取当前公司
            company = self._extract_company(cleaned_content)
            if company:
                result['current_company'] = company
            
            # 提取工作年限
            experience = self._extract_experience(cleaned_content)
            if experience:
                result['work_experience'] = experience
            
            # 提取联系方式
            phone = self._extract_phone(cleaned_content)
            if phone:
                result['phone'] = phone
            
            email = self._extract_email(cleaned_content)
            if email:
                result['email'] = email
            
            # 提取其他信息
            additional_info = self._extract_additional_info(cleaned_content, result)
            if additional_info:
                result['additional_info'] = additional_info
            
            logger.info(f"邮件解析完成，提取到 {len(result)} 个字段")
            return result
            
        except Exception as e:
            logger.error(f"解析邮件异常: {e}")
            return {}
    
    def _clean_email_content(self, content: str) -> str:
        """清理邮件内容
        
        Args:
            content (str): 原始邮件内容
            
        Returns:
            str: 清理后的内容
        """
        # 移除HTML标签
        content = re.sub(r'<[^>]+>', '', content)
        
        # 移除多余的空白字符
        content = re.sub(r'\s+', ' ', content)
        
        # 移除邮件签名（简单处理）
        content = re.sub(r'--\s*$.*', '', content, flags=re.DOTALL)
        
        # 移除引用内容（以>开头的行）
        lines = content.split('\n')
        cleaned_lines = [line for line in lines if not line.strip().startswith('>')]
        content = '\n'.join(cleaned_lines)
        
        return content.strip()
    
    def _extract_salary(self, content: str) -> Optional[str]:
        """提取期望薪资
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[str]: 期望薪资或None
        """
        for pattern in self.patterns['salary']:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                salary_str = match.group(1).strip()
                # 标准化薪资格式
                return self._normalize_salary(salary_str)
        
        return None
    
    def _normalize_salary(self, salary_str: str) -> str:
        """标准化薪资格式
        
        Args:
            salary_str (str): 原始薪资字符串
            
        Returns:
            str: 标准化后的薪资
        """
        # 处理k、K、万、千等单位
        salary_str = salary_str.lower()
        
        if 'k' in salary_str:
            salary_str = salary_str.replace('k', '000')
        elif '万' in salary_str:
            # 将万转换为具体数字
            salary_str = re.sub(r'([0-9]+(?:\.[0-9]+)?)万', lambda m: str(int(float(m.group(1)) * 10000)), salary_str)
        elif '千' in salary_str:
            salary_str = re.sub(r'([0-9]+(?:\.[0-9]+)?)千', lambda m: str(int(float(m.group(1)) * 1000)), salary_str)
        
        return salary_str
    
    def _extract_start_date(self, content: str) -> Optional[str]:
        """提取到岗时间
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[str]: 到岗时间或None
        """
        for pattern in self.patterns['start_date']:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                date_str = match.group(1).strip()
                # 标准化日期格式
                return self._normalize_date(date_str)
        
        return None
    
    def _normalize_date(self, date_str: str) -> str:
        """标准化日期格式
        
        Args:
            date_str (str): 原始日期字符串
            
        Returns:
            str: 标准化后的日期
        """
        # 处理相对时间（如"2个月后"）
        relative_match = re.search(r'([0-9]+)[个]?([月周天日])后?', date_str)
        if relative_match:
            num = int(relative_match.group(1))
            unit = relative_match.group(2)
            
            from datetime import datetime, timedelta
            now = datetime.now()
            
            if unit == '月':
                # 简单处理，假设一个月30天
                future_date = now + timedelta(days=num * 30)
            elif unit == '周':
                future_date = now + timedelta(weeks=num)
            elif unit in ['天', '日']:
                future_date = now + timedelta(days=num)
            else:
                return date_str
            
            return future_date.strftime('%Y-%m-%d')
        
        # 处理绝对日期
        # 替换中文字符
        date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '').replace('号', '')
        
        # 确保格式为YYYY-MM-DD
        date_match = re.search(r'([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})', date_str)
        if date_match:
            year, month, day = date_match.groups()
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        return date_str
    
    def _extract_company(self, content: str) -> Optional[str]:
        """提取当前公司
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[str]: 公司名称或None
        """
        for pattern in self.patterns['company']:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                company = match.group(1).strip()
                # 清理公司名称
                company = re.sub(r'[，。；;,\s]+$', '', company)
                if len(company) > 2:  # 过滤太短的匹配
                    return company
        
        return None
    
    def _extract_experience(self, content: str) -> Optional[int]:
        """提取工作年限
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[int]: 工作年限或None
        """
        for pattern in self.patterns['experience']:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                try:
                    experience = float(match.group(1))
                    return int(experience)
                except ValueError:
                    continue
        
        return None
    
    def _extract_phone(self, content: str) -> Optional[str]:
        """提取电话号码
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[str]: 电话号码或None
        """
        for pattern in self.patterns['phone']:
            match = re.search(pattern, content)
            if match:
                phone = match.group(1).strip()
                # 验证手机号格式
                if re.match(r'^1[3-9][0-9]{9}$', phone):
                    return phone
        
        return None
    
    def _extract_email(self, content: str) -> Optional[str]:
        """提取邮箱地址
        
        Args:
            content (str): 邮件内容
            
        Returns:
            Optional[str]: 邮箱地址或None
        """
        for pattern in self.patterns['email']:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                email = match.group(1).strip().lower()
                # 简单验证邮箱格式
                if '@' in email and '.' in email.split('@')[1]:
                    return email
        
        return None
    
    def _extract_additional_info(self, content: str, extracted_fields: Dict[str, Any]) -> Optional[str]:
        """提取其他信息
        
        Args:
            content (str): 邮件内容
            extracted_fields (Dict[str, Any]): 已提取的字段
            
        Returns:
            Optional[str]: 其他信息或None
        """
        # 移除已提取的信息
        remaining_content = content
        
        # 移除已识别的模式
        for field_patterns in self.patterns.values():
            for pattern in field_patterns:
                remaining_content = re.sub(pattern, '', remaining_content, flags=re.IGNORECASE)
        
        # 移除常见的无用信息
        useless_patterns = [
            r'谢谢[！!]*',
            r'感谢[！!]*',
            r'此致敬礼[！!]*',
            r'祝好[！!]*',
            r'期待[您的]?回复[！!]*',
            r'如有[任何]?问题.*联系[我们]?[！!]*'
        ]
        
        for pattern in useless_patterns:
            remaining_content = re.sub(pattern, '', remaining_content, flags=re.IGNORECASE)
        
        # 清理剩余内容
        remaining_content = re.sub(r'\s+', ' ', remaining_content).strip()
        
        # 如果剩余内容有意义，返回它
        if len(remaining_content) > 10 and not re.match(r'^[\s\n\r，。；;,]+$', remaining_content):
            return remaining_content
        
        return None
    
    def extract_candidate_name_from_subject(self, subject: str) -> Optional[str]:
        """从邮件主题提取面试者姓名
        
        Args:
            subject (str): 邮件主题
            
        Returns:
            Optional[str]: 面试者姓名或None
        """
        # 匹配格式：【岗位】面试邀请 - 姓名
        name_patterns = [
            r'【.*?】.*?-\s*([^\s]+)\s*$',
            r'面试邀请.*?-\s*([^\s]+)\s*$',
            r'Re:\s*【.*?】.*?-\s*([^\s]+)\s*$'
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, subject)
            if match:
                name = match.group(1).strip()
                if len(name) >= 2:  # 姓名至少2个字符
                    return name
        
        return None
    
    def is_interview_reply(self, subject: str, content: str) -> bool:
        """判断是否为面试回复邮件
        
        Args:
            subject (str): 邮件主题
            content (str): 邮件内容
            
        Returns:
            bool: 是否为面试回复
        """
        # 检查主题是否包含面试相关关键词
        subject_keywords = ['面试', '邀请', 'interview', 'invitation']
        subject_match = any(keyword in subject.lower() for keyword in subject_keywords)
        
        # 检查内容是否包含回复相关关键词
        content_keywords = ['期望薪资', '到岗时间', '当前公司', '工作年限', '谢谢', '感谢']
        content_match = any(keyword in content for keyword in content_keywords)
        
        return subject_match and content_match