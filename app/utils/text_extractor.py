#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本提取工具类

提供文本处理、信息提取等功能。
"""

import re
import openai
from typing import Dict, List, Optional, Any, Union
from loguru import logger
from app.config import Config

class TextExtractor:
    """文本提取器
    
    使用规则和AI结合的方式提取文本中的关键信息。
    """
    
    def __init__(self):
        """初始化文本提取器"""
        self.openai_client = None
        
        # 初始化OpenAI客户端
        if Config.OPENAI_API_KEY:
            try:
                openai.api_key = Config.OPENAI_API_KEY
                if Config.OPENAI_BASE_URL:
                    openai.api_base = Config.OPENAI_BASE_URL
                self.openai_client = openai
                logger.info("OpenAI客户端初始化成功")
            except Exception as e:
                logger.warning(f"OpenAI客户端初始化失败: {e}")
        
        # 定义提取模板
        self.extraction_templates = {
            'candidate_info': {
                'prompt': """
请从以下邮件内容中提取面试者的基本信息，以JSON格式返回：

邮件内容：
{content}

请提取以下字段（如果存在）：
- expected_salary: 期望薪资
- earliest_start_date: 最早到岗时间
- current_company: 当前公司
- work_experience: 工作年限（数字）
- phone: 手机号码
- email: 邮箱地址
- additional_info: 其他重要信息

只返回JSON格式的结果，不要包含其他文字。
""",
                'fields': ['expected_salary', 'earliest_start_date', 'current_company', 'work_experience', 'phone', 'email', 'additional_info']
            },
            'interview_feedback': {
                'prompt': """
请从以下面试反馈中提取关键信息，以JSON格式返回：

反馈内容：
{content}

请提取以下字段（如果存在）：
- overall_rating: 总体评价（优秀/良好/一般/较差）
- technical_skills: 技术能力评价
- communication_skills: 沟通能力评价
- experience_match: 经验匹配度
- recommendation: 是否推荐录用（是/否）
- salary_suggestion: 薪资建议
- concerns: 主要顾虑
- strengths: 主要优势

只返回JSON格式的结果，不要包含其他文字。
""",
                'fields': ['overall_rating', 'technical_skills', 'communication_skills', 'experience_match', 'recommendation', 'salary_suggestion', 'concerns', 'strengths']
            }
        }
        
        logger.info("文本提取器初始化完成")
    
    def extract_with_ai(self, content: str, template_name: str) -> Dict[str, Any]:
        """使用AI提取信息
        
        Args:
            content (str): 要提取的文本内容
            template_name (str): 提取模板名称
            
        Returns:
            Dict[str, Any]: 提取的信息
        """
        if not self.openai_client:
            logger.warning("OpenAI客户端未初始化，无法使用AI提取")
            return {}
        
        if template_name not in self.extraction_templates:
            logger.error(f"未知的提取模板: {template_name}")
            return {}
        
        template = self.extraction_templates[template_name]
        prompt = template['prompt'].format(content=content)
        
        try:
            response = self.openai_client.ChatCompletion.create(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个专业的信息提取助手，擅长从文本中准确提取结构化信息。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 尝试解析JSON
            import json
            try:
                result = json.loads(result_text)
                logger.info(f"AI提取成功，模板: {template_name}")
                return result
            except json.JSONDecodeError:
                logger.error(f"AI返回的结果不是有效的JSON: {result_text}")
                return {}
                
        except Exception as e:
            logger.error(f"AI提取异常: {e}")
            return {}
    
    def extract_candidate_info(self, content: str, use_ai: bool = True) -> Dict[str, Any]:
        """提取面试者信息
        
        Args:
            content (str): 邮件内容
            use_ai (bool): 是否使用AI提取
            
        Returns:
            Dict[str, Any]: 提取的信息
        """
        result = {}
        
        # 首先使用规则提取
        rule_result = self._extract_with_rules(content)
        result.update(rule_result)
        
        # 如果启用AI且有OpenAI客户端，使用AI补充提取
        if use_ai and self.openai_client:
            ai_result = self.extract_with_ai(content, 'candidate_info')
            
            # 合并结果，AI结果优先级更高
            for key, value in ai_result.items():
                if value and (key not in result or not result[key]):
                    result[key] = value
        
        logger.info(f"面试者信息提取完成，共提取 {len(result)} 个字段")
        return result
    
    def extract_interview_feedback(self, content: str, use_ai: bool = True) -> Dict[str, Any]:
        """提取面试反馈信息
        
        Args:
            content (str): 反馈内容
            use_ai (bool): 是否使用AI提取
            
        Returns:
            Dict[str, Any]: 提取的信息
        """
        if use_ai and self.openai_client:
            result = self.extract_with_ai(content, 'interview_feedback')
            logger.info(f"面试反馈提取完成，共提取 {len(result)} 个字段")
            return result
        else:
            # 使用规则提取面试反馈
            result = self._extract_feedback_with_rules(content)
            logger.info(f"面试反馈规则提取完成，共提取 {len(result)} 个字段")
            return result
    
    def _extract_with_rules(self, content: str) -> Dict[str, Any]:
        """使用规则提取信息
        
        Args:
            content (str): 文本内容
            
        Returns:
            Dict[str, Any]: 提取的信息
        """
        result = {}
        
        # 期望薪资
        salary_patterns = [
            r'期望薪资[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
            r'薪资期望[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
            r'([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)\s*[/月每月]'
        ]
        
        for pattern in salary_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result['expected_salary'] = self._normalize_salary(match.group(1))
                break
        
        # 到岗时间
        date_patterns = [
            r'最[早快]到岗时间[：:]*\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)',
            r'到岗时间[：:]*\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)',
            r'可以[在于]?\s*([0-9]{4}[-年][0-9]{1,2}[-月][0-9]{1,2}[日号]?)\s*[开始到岗入职]'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result['earliest_start_date'] = self._normalize_date(match.group(1))
                break
        
        # 当前公司
        company_patterns = [
            r'当前公司[：:]*\s*([^\n\r，。；;,]+)',
            r'现在[在的]?公司[：:]*\s*([^\n\r，。；;,]+)',
            r'就职[于在]?[：:]*\s*([^\n\r，。；;,]+)'
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                company = match.group(1).strip()
                company = re.sub(r'[，。；;,\s]+$', '', company)
                if len(company) > 2:
                    result['current_company'] = company
                    break
        
        # 工作年限
        experience_patterns = [
            r'工作年限[：:]*\s*([0-9]+(?:\.[0-9]+)?)\s*年',
            r'工作经验[：:]*\s*([0-9]+(?:\.[0-9]+)?)\s*年',
            r'([0-9]+(?:\.[0-9]+)?)\s*年\s*[工作从业]经验'
        ]
        
        for pattern in experience_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                try:
                    result['work_experience'] = int(float(match.group(1)))
                    break
                except ValueError:
                    continue
        
        # 手机号
        phone_match = re.search(r'([0-9]{11})', content)
        if phone_match:
            phone = phone_match.group(1)
            if re.match(r'^1[3-9][0-9]{9}$', phone):
                result['phone'] = phone
        
        # 邮箱
        email_match = re.search(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', content, re.IGNORECASE)
        if email_match:
            result['email'] = email_match.group(1).lower()
        
        return result
    
    def _extract_feedback_with_rules(self, content: str) -> Dict[str, Any]:
        """使用规则提取面试反馈
        
        Args:
            content (str): 反馈内容
            
        Returns:
            Dict[str, Any]: 提取的信息
        """
        result = {}
        
        # 总体评价
        rating_patterns = [
            r'总体评价[：:]*\s*(优秀|良好|一般|较差)',
            r'整体[表现评价][：:]*\s*(优秀|良好|一般|较差)',
            r'(优秀|良好|一般|较差)\s*的[面试表现候选人]'
        ]
        
        for pattern in rating_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result['overall_rating'] = match.group(1)
                break
        
        # 推荐录用
        recommendation_patterns = [
            r'[是否]?推荐录用[：:]*\s*(是|否|推荐|不推荐)',
            r'录用建议[：:]*\s*(是|否|推荐|不推荐)',
            r'(推荐|不推荐)\s*录用'
        ]
        
        for pattern in recommendation_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                rec = match.group(1)
                result['recommendation'] = '是' if rec in ['是', '推荐'] else '否'
                break
        
        # 薪资建议
        salary_suggestion_patterns = [
            r'薪资建议[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
            r'建议薪资[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)',
            r'可给[予到]?[：:]*\s*([0-9]+(?:[kK万千]|000)*(?:-[0-9]+(?:[kK万千]|000)*)?)']
        
        for pattern in salary_suggestion_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result['salary_suggestion'] = self._normalize_salary(match.group(1))
                break
        
        return result
    
    def _normalize_salary(self, salary_str: str) -> str:
        """标准化薪资格式
        
        Args:
            salary_str (str): 原始薪资字符串
            
        Returns:
            str: 标准化后的薪资
        """
        salary_str = salary_str.lower()
        
        if 'k' in salary_str:
            salary_str = salary_str.replace('k', '000')
        elif '万' in salary_str:
            salary_str = re.sub(r'([0-9]+(?:\.[0-9]+)?)万', lambda m: str(int(float(m.group(1)) * 10000)), salary_str)
        elif '千' in salary_str:
            salary_str = re.sub(r'([0-9]+(?:\.[0-9]+)?)千', lambda m: str(int(float(m.group(1)) * 1000)), salary_str)
        
        return salary_str
    
    def _normalize_date(self, date_str: str) -> str:
        """标准化日期格式
        
        Args:
            date_str (str): 原始日期字符串
            
        Returns:
            str: 标准化后的日期
        """
        # 替换中文字符
        date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '').replace('号', '')
        
        # 确保格式为YYYY-MM-DD
        date_match = re.search(r'([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})', date_str)
        if date_match:
            year, month, day = date_match.groups()
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        return date_str
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """提取关键词
        
        Args:
            text (str): 文本内容
            max_keywords (int): 最大关键词数量
            
        Returns:
            List[str]: 关键词列表
        """
        # 简单的关键词提取（基于词频）
        import jieba
        from collections import Counter
        
        # 分词
        words = jieba.lcut(text)
        
        # 过滤停用词和短词
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        filtered_words = [word for word in words if len(word) > 1 and word not in stop_words]
        
        # 统计词频
        word_freq = Counter(filtered_words)
        
        # 返回最高频的关键词
        keywords = [word for word, freq in word_freq.most_common(max_keywords)]
        
        return keywords
    
    def summarize_text(self, text: str, max_length: int = 200) -> str:
        """文本摘要
        
        Args:
            text (str): 原始文本
            max_length (int): 最大摘要长度
            
        Returns:
            str: 文本摘要
        """
        if len(text) <= max_length:
            return text
        
        # 简单的摘要：取前面的句子
        sentences = re.split(r'[。！？\n]', text)
        summary = ''
        
        for sentence in sentences:
            if len(summary + sentence) <= max_length:
                summary += sentence + '。'
            else:
                break
        
        return summary.strip()
    
    def clean_text(self, text: str) -> str:
        """清理文本
        
        Args:
            text (str): 原始文本
            
        Returns:
            str: 清理后的文本
        """
        # 移除HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        
        # 移除特殊字符
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\xff]', '', text)
        
        return text.strip()