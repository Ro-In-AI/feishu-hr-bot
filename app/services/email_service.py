#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
邮件服务模块

提供邮件发送、接收、解析等功能。
"""

import smtplib
import imaplib
import email
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from loguru import logger
from app.config import Config
from app.utils.email_parser import EmailParser
from app.utils.text_extractor import TextExtractor

class EmailService:
    """邮件服务类
    
    提供邮件的发送、接收、解析等功能。
    """
    
    def __init__(self):
        """初始化邮件服务"""
        self.smtp_server = Config.SMTP_SERVER
        self.smtp_port = Config.SMTP_PORT
        self.smtp_use_tls = Config.SMTP_USE_TLS
        self.imap_server = Config.IMAP_SERVER
        self.imap_port = Config.IMAP_PORT
        self.imap_use_ssl = Config.IMAP_USE_SSL
        self.username = Config.EMAIL_USERNAME
        self.password = Config.EMAIL_PASSWORD
        
        self.email_parser = EmailParser()
        self.text_extractor = TextExtractor()
        
        logger.info("邮件服务初始化完成")
    
    def send_interview_email(self, candidate_info: Dict[str, Any]) -> bool:
        """发送面试邮件
        
        Args:
            candidate_info (Dict[str, Any]): 面试者信息
            
        Returns:
            bool: 发送是否成功
        """
        try:
            # 生成邮件内容
            subject = f"【{candidate_info['position']}】面试邀请 - {candidate_info['name']}"
            body = self._generate_interview_email_body(candidate_info)
            
            # 发送邮件
            success = self.send_email(
                to_email=candidate_info['email'],
                subject=subject,
                body=body,
                is_html=True
            )
            
            if success:
                logger.info(f"面试邮件发送成功: {candidate_info['email']}")
            else:
                logger.error(f"面试邮件发送失败: {candidate_info['email']}")
            
            return success
            
        except Exception as e:
            logger.error(f"发送面试邮件异常: {e}")
            return False
    
    def send_email(self, to_email: str, subject: str, body: str, 
                   is_html: bool = False, cc_emails: List[str] = None) -> bool:
        """发送邮件
        
        Args:
            to_email (str): 收件人邮箱
            subject (str): 邮件主题
            body (str): 邮件正文
            is_html (bool): 是否为HTML格式
            cc_emails (List[str], optional): 抄送邮箱列表
            
        Returns:
            bool: 发送是否成功
        """
        try:
            # 创建邮件对象
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = to_email
            msg['Subject'] = subject
            
            if cc_emails:
                msg['Cc'] = ', '.join(cc_emails)
            
            # 添加邮件正文
            if is_html:
                msg.attach(MIMEText(body, 'html', 'utf-8'))
            else:
                msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 连接SMTP服务器并发送邮件
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.smtp_use_tls:
                    server.starttls()
                
                server.login(self.username, self.password)
                
                recipients = [to_email]
                if cc_emails:
                    recipients.extend(cc_emails)
                
                server.send_message(msg, to_addrs=recipients)
            
            logger.info(f"邮件发送成功: {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False
    
    def check_new_emails(self, since_date: datetime = None) -> List[Dict[str, Any]]:
        """检查新邮件
        
        Args:
            since_date (datetime, optional): 检查此日期之后的邮件
            
        Returns:
            List[Dict[str, Any]]: 新邮件列表
        """
        try:
            emails = []
            
            # 连接IMAP服务器
            if self.imap_use_ssl:
                mail = imaplib.IMAP4_SSL(self.imap_server, self.imap_port)
            else:
                mail = imaplib.IMAP4(self.imap_server, self.imap_port)
            
            mail.login(self.username, self.password)
            mail.select('INBOX')
            
            # 构建搜索条件
            search_criteria = 'UNSEEN'  # 未读邮件
            if since_date:
                date_str = since_date.strftime('%d-%b-%Y')
                search_criteria = f'(UNSEEN SINCE {date_str})'
            
            # 搜索邮件
            status, messages = mail.search(None, search_criteria)
            
            if status == 'OK':
                email_ids = messages[0].split()
                
                for email_id in email_ids:
                    # 获取邮件内容
                    status, msg_data = mail.fetch(email_id, '(RFC822)')
                    
                    if status == 'OK':
                        email_body = msg_data[0][1]
                        email_message = email.message_from_bytes(email_body)
                        
                        # 解析邮件
                        parsed_email = self._parse_email(email_message)
                        if parsed_email:
                            emails.append(parsed_email)
            
            mail.close()
            mail.logout()
            
            logger.info(f"检查到 {len(emails)} 封新邮件")
            return emails
            
        except Exception as e:
            logger.error(f"检查邮件异常: {e}")
            return []
    
    def parse_candidate_reply(self, email_content: str, email_subject: str) -> Optional[Dict[str, Any]]:
        """解析面试者邮件回复
        
        Args:
            email_content (str): 邮件内容
            email_subject (str): 邮件主题
            
        Returns:
            Optional[Dict[str, Any]]: 解析出的信息或None
        """
        try:
            # 使用文本提取器解析邮件内容
            extracted_info = self.text_extractor.extract_candidate_info(email_content)
            
            # 从邮件主题中提取面试者姓名（如果可能）
            name_match = re.search(r'【.*】.*?-\s*(.*?)$', email_subject)
            if name_match:
                extracted_info['name'] = name_match.group(1).strip()
            
            logger.info(f"邮件回复解析完成: {extracted_info}")
            return extracted_info
            
        except Exception as e:
            logger.error(f"解析邮件回复异常: {e}")
            return None
    
    def _parse_email(self, email_message) -> Optional[Dict[str, Any]]:
        """解析邮件消息
        
        Args:
            email_message: 邮件消息对象
            
        Returns:
            Optional[Dict[str, Any]]: 解析后的邮件信息
        """
        try:
            # 获取邮件头信息
            subject = self._decode_header(email_message.get('Subject', ''))
            from_email = self._decode_header(email_message.get('From', ''))
            to_email = self._decode_header(email_message.get('To', ''))
            date_str = email_message.get('Date', '')
            message_id = email_message.get('Message-ID', '')
            
            # 解析发件人邮箱
            from_address = self._extract_email_address(from_email)
            
            # 获取邮件正文
            body = self._extract_email_body(email_message)
            
            # 解析日期
            email_date = None
            if date_str:
                try:
                    email_date = email.utils.parsedate_to_datetime(date_str)
                except:
                    pass
            
            return {
                'subject': subject,
                'from_email': from_address,
                'to_email': to_email,
                'body': body,
                'date': email_date,
                'message_id': message_id
            }
            
        except Exception as e:
            logger.error(f"解析邮件异常: {e}")
            return None
    
    def _decode_header(self, header_value: str) -> str:
        """解码邮件头
        
        Args:
            header_value (str): 头部值
            
        Returns:
            str: 解码后的值
        """
        try:
            decoded_parts = decode_header(header_value)
            decoded_string = ''
            
            for part, encoding in decoded_parts:
                if isinstance(part, bytes):
                    if encoding:
                        decoded_string += part.decode(encoding)
                    else:
                        decoded_string += part.decode('utf-8', errors='ignore')
                else:
                    decoded_string += part
            
            return decoded_string
            
        except Exception as e:
            logger.error(f"解码邮件头异常: {e}")
            return header_value
    
    def _extract_email_address(self, email_string: str) -> str:
        """从邮件字符串中提取邮箱地址
        
        Args:
            email_string (str): 包含邮箱的字符串
            
        Returns:
            str: 邮箱地址
        """
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(email_pattern, email_string)
        return match.group(0) if match else email_string
    
    def _extract_email_body(self, email_message) -> str:
        """提取邮件正文
        
        Args:
            email_message: 邮件消息对象
            
        Returns:
            str: 邮件正文
        """
        body = ""
        
        try:
            if email_message.is_multipart():
                for part in email_message.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get('Content-Disposition'))
                    
                    # 跳过附件
                    if 'attachment' in content_disposition:
                        continue
                    
                    if content_type == 'text/plain':
                        charset = part.get_content_charset() or 'utf-8'
                        body = part.get_payload(decode=True).decode(charset, errors='ignore')
                        break
                    elif content_type == 'text/html' and not body:
                        charset = part.get_content_charset() or 'utf-8'
                        html_body = part.get_payload(decode=True).decode(charset, errors='ignore')
                        # 简单的HTML转文本（可以使用更复杂的库如BeautifulSoup）
                        body = re.sub(r'<[^>]+>', '', html_body)
            else:
                charset = email_message.get_content_charset() or 'utf-8'
                body = email_message.get_payload(decode=True).decode(charset, errors='ignore')
            
        except Exception as e:
            logger.error(f"提取邮件正文异常: {e}")
        
        return body.strip()
    
    def _generate_interview_email_body(self, candidate_info: Dict[str, Any]) -> str:
        """生成面试邮件正文
        
        Args:
            candidate_info (Dict[str, Any]): 面试者信息
            
        Returns:
            str: 邮件正文HTML
        """
        template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>面试邀请</title>
        </head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #2c3e50;">面试邀请</h2>
                
                <p>尊敬的 {candidate_info['name']} 先生/女士：</p>
                
                <p>您好！感谢您对我们公司 <strong>{candidate_info['position']}</strong> 岗位的关注和申请。</p>
                
                <p>经过初步筛选，您的简历符合我们的基本要求。为了更好地了解您的能力和经验，我们诚邀您参加面试。</p>
                
                <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid #007bff; margin: 20px 0;">
                    <h3 style="margin-top: 0; color: #007bff;">请您回复以下信息：</h3>
                    <ul>
                        <li><strong>期望薪资：</strong>请提供您的薪资期望范围</li>
                        <li><strong>最快到岗时间：</strong>如果录用，您最快什么时候可以到岗</li>
                        <li><strong>当前公司：</strong>您目前就职的公司名称（可选）</li>
                        <li><strong>工作年限：</strong>您的相关工作经验年限</li>
                        <li><strong>其他信息：</strong>其他您认为需要说明的信息</li>
                    </ul>
                </div>
                
                <p>请您在收到此邮件后的 <strong>3个工作日内</strong> 回复上述信息，我们会根据您的回复安排具体的面试时间。</p>
                
                <p>如有任何疑问，请随时联系我们。</p>
                
                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee;">
                    <p>此致<br>敬礼！</p>
                    <p><strong>人力资源部</strong><br>
                    邮箱：{self.username}<br>
                    电话：400-xxx-xxxx</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return template
    
    @staticmethod
    def get_instance():
        """获取邮件服务单例
        
        Returns:
            EmailService: 邮件服务实例
        """
        if not hasattr(EmailService, '_instance'):
            EmailService._instance = EmailService()
        return EmailService._instance