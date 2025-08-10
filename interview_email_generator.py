#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
面试邮件生成器
根据候选人信息自动生成面试邀请邮件
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional

class InterviewEmailGenerator:
    """面试邮件生成器类"""
    
    def __init__(self):
        # 邮件模板
        self.email_template = """
主题: {company_name}面试邀请 - {position}岗位

尊敬的{candidate_name}，

您好！

感谢您对{company_name}{position}岗位的关注和投递简历。经过初步筛选，我们认为您的背景和经验与该岗位要求较为匹配，诚邀您参加我们的面试。

面试详情如下：
📅 面试时间：{interview_date} {interview_time}
📍 面试地点：{interview_location}
👥 面试形式：{interview_type}
⏰ 预计时长：{interview_duration}

面试安排：
{interview_agenda}

请您提前准备以下材料：
{required_materials}

如果您无法按时参加面试，请提前24小时联系我们重新安排时间。

联系方式：
📧 邮箱：{hr_email}
📱 电话：{hr_phone}

期待与您的见面！

此致
敬礼！

{company_name}人力资源部
{hr_name}
{current_date}
"""
        
        # Markdown邮件模板
        self.markdown_template = """
# {company_name}面试邀请 - {position}岗位

## 候选人信息
**姓名：** {candidate_name}  
**岗位：** {position}

---

尊敬的 **{candidate_name}**，

您好！

感谢您对 **{company_name}** {position}岗位的关注和投递简历。经过初步筛选，我们认为您的背景和经验与该岗位要求较为匹配，诚邀您参加我们的面试。

## 📅 面试详情

| 项目 | 详情 |
|------|------|
| **面试时间** | {interview_date} {interview_time} |
| **面试地点** | {interview_location} |
| **面试形式** | {interview_type} |
| **预计时长** | {interview_duration} |

## 📋 面试安排

{interview_agenda}

## 📄 请您提前准备以下材料

{required_materials}

## ⚠️ 重要提醒

> 如果您无法按时参加面试，请提前24小时联系我们重新安排时间。

## 📞 联系方式

- **📧 邮箱：** {hr_email}
- **📱 电话：** {hr_phone}

---

期待与您的见面！

**此致敬礼！**

**{company_name}人力资源部**  
**{hr_name}**  
*{current_date}*
""".strip()
        
        # 默认配置
        self.default_config = {
            "company_name": "公司",
            "hr_name": "HR",
            "hr_email": "hr@company.com",
            "hr_phone": "400-000-0000",
            "interview_location": "公司会议室",
            "interview_type": "现场面试",
            "interview_duration": "1小时",
            "interview_agenda": "• 自我介绍（5分钟）\n• 技能评估（30分钟）\n• 项目经验交流（20分钟）\n• Q&A环节（5分钟）",
            "required_materials": "• 身份证原件\n• 学历证书原件\n• 相关工作证明\n• 作品集（如适用）"
        }
    
    def generate_interview_email(self, 
                               candidate_info: Dict, 
                               interview_datetime: str = None,
                               custom_config: Dict = None) -> str:
        """
        生成面试邀请邮件
        
        Args:
            candidate_info: 候选人信息字典
            interview_datetime: 面试时间 (格式: "YYYY-MM-DD HH:MM")
            custom_config: 自定义配置
            
        Returns:
            生成的邮件内容
        """
        # 合并配置
        config = self.default_config.copy()
        if custom_config:
            config.update(custom_config)
        
        # 处理面试时间
        if not interview_datetime:
            # 默认安排在3天后的上午10点
            interview_dt = datetime.now() + timedelta(days=3)
            interview_dt = interview_dt.replace(hour=10, minute=0, second=0, microsecond=0)
        else:
            interview_dt = datetime.strptime(interview_datetime, "%Y-%m-%d %H:%M")
        
        interview_date = interview_dt.strftime("%Y年%m月%d日")
        interview_time = interview_dt.strftime("%H:%M")
        current_date = datetime.now().strftime("%Y年%m月%d日")
        
        # 从候选人信息中提取字段
        candidate_name = self._extract_candidate_name(candidate_info)
        position = self._extract_position(candidate_info)
        
        # 填充邮件模板
        email_content = self.email_template.format(
            company_name=config["company_name"],
            candidate_name=candidate_name,
            position=position,
            interview_date=interview_date,
            interview_time=interview_time,
            interview_location=config["interview_location"],
            interview_type=config["interview_type"],
            interview_duration=config["interview_duration"],
            interview_agenda=config["interview_agenda"],
            required_materials=config["required_materials"],
            hr_email=config["hr_email"],
            hr_phone=config["hr_phone"],
            hr_name=config["hr_name"],
            current_date=current_date
        )
        
        return email_content
    
    def generate_interview_email_markdown(self, 
                                        candidate_info: Dict,
                                        interview_datetime: str = None,
                                        custom_config: Dict = None) -> str:
        """
        生成Markdown格式的面试邀请邮件
        
        Args:
            candidate_info: 候选人信息字典
            interview_datetime: 面试时间 (格式: "YYYY-MM-DD HH:MM")
            custom_config: 自定义配置字典
            
        Returns:
            Markdown格式的邮件内容
        """
        # 合并配置
        config = self.default_config.copy()
        if custom_config:
            config.update(custom_config)
        
        # 处理面试时间
        if interview_datetime:
            try:
                dt = datetime.strptime(interview_datetime, "%Y-%m-%d %H:%M")
                interview_date = dt.strftime("%Y年%m月%d日")
                interview_time = dt.strftime("%H:%M")
            except ValueError:
                interview_date = "待定"
                interview_time = ""
        else:
            # 默认设置为明天上午10点
            tomorrow = datetime.now() + timedelta(days=1)
            interview_date = tomorrow.strftime("%Y年%m月%d日")
            interview_time = "10:00"
        
        # 当前日期
        current_date = datetime.now().strftime("%Y年%m月%d日")
        
        # 提取候选人信息
        candidate_name = self._extract_candidate_name(candidate_info)
        position = self._extract_position(candidate_info)
        
        # 填充Markdown模板
        email_content = self.markdown_template.format(
            company_name=config["company_name"],
            candidate_name=candidate_name,
            position=position,
            interview_date=interview_date,
            interview_time=interview_time,
            interview_location=config["interview_location"],
            interview_type=config["interview_type"],
            interview_duration=config["interview_duration"],
            interview_agenda=config["interview_agenda"],
            required_materials=config["required_materials"],
            hr_email=config["hr_email"],
            hr_phone=config["hr_phone"],
            hr_name=config["hr_name"],
            current_date=current_date
        )
        
        return email_content
    
    def _extract_candidate_name(self, candidate_info: Dict) -> str:
        """从候选人信息中提取姓名"""
        # 尝试多种可能的字段名
        name_fields = ["候选人姓名", "姓名", "name", "真实姓名"]
        
        for field in name_fields:
            if field in candidate_info:
                return str(candidate_info[field])
        
        # 如果没有找到姓名字段，返回默认值
        return "候选人"
    
    def _extract_position(self, candidate_info: Dict) -> str:
        """从候选人信息中提取岗位信息"""
        # 尝试多种可能的字段名
        position_fields = ["应聘岗位", "岗位", "position", "职位", "目标岗位"]
        
        for field in position_fields:
            if field in candidate_info:
                return str(candidate_info[field])
        
        # 如果没有找到岗位字段，返回默认值
        return "相关岗位"
    
    def generate_batch_emails(self, 
                            candidates_list: List[Dict],
                            interview_datetime: str = None,
                            custom_config: Dict = None) -> List[Dict]:
        """
        批量生成面试邮件
        
        Args:
            candidates_list: 候选人信息列表
            interview_datetime: 面试时间
            custom_config: 自定义配置
            
        Returns:
            包含邮件内容的字典列表
        """
        emails = []
        
        for candidate in candidates_list:
            email_content = self.generate_interview_email(
                candidate, interview_datetime, custom_config
            )
            
            emails.append({
                "candidate_name": self._extract_candidate_name(candidate),
                "candidate_info": candidate,
                "email_content": email_content,
                "subject": f"{custom_config.get('company_name', '公司') if custom_config else '公司'}面试邀请 - {self._extract_position(candidate)}岗位"
            })
        
        return emails
    
    def generate_batch_emails_markdown(self, 
                                     candidates_list: List[Dict],
                                     interview_datetime: str = None,
                                     custom_config: Dict = None) -> List[Dict]:
        """
        批量生成Markdown格式的面试邮件
        
        Args:
            candidates_list: 候选人信息列表
            interview_datetime: 面试时间
            custom_config: 自定义配置
            
        Returns:
            包含Markdown邮件内容的字典列表
        """
        emails = []
        
        for candidate in candidates_list:
            email_content = self.generate_interview_email_markdown(
                candidate, interview_datetime, custom_config
            )
            
            emails.append({
                "candidate_name": self._extract_candidate_name(candidate),
                "candidate_info": candidate,
                "email_content": email_content,
                "subject": f"{custom_config.get('company_name', '公司') if custom_config else '公司'}面试邀请 - {self._extract_position(candidate)}岗位"
            })
        
        return emails
    
    def save_emails_to_file(self, emails: List[Dict], filename: str = None):
        """将生成的邮件保存到文件"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"interview_emails_{timestamp}.txt"
        
        with open(filename, 'w', encoding='utf-8') as f:
            for i, email in enumerate(emails, 1):
                f.write(f"=== 邮件 {i}: {email['candidate_name']} ===\n")
                f.write(f"主题: {email['subject']}\n")
                f.write("内容:\n")
                f.write(email['email_content'])
                f.write("\n\n" + "="*50 + "\n\n")
        
        print(f"✅ 邮件已保存到文件: {filename}")
        return filename
    
    def save_emails_to_markdown_files(self, emails: List[Dict], output_dir: str = None):
        """
        将生成的邮件保存为单独的Markdown文件
        
        Args:
            emails: 邮件列表
            output_dir: 输出目录，如果不指定则使用当前目录下的markdown_emails文件夹
            
        Returns:
            保存的文件列表
        """
        import os
        
        if not output_dir:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = f"markdown_emails_{timestamp}"
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        saved_files = []
        
        for i, email in enumerate(emails, 1):
            # 生成文件名（去除特殊字符）
            safe_name = email['candidate_name'].replace(' ', '_').replace('/', '_')
            position = self._extract_position(email['candidate_info']).replace(' ', '_').replace('/', '_')
            filename = f"{i:02d}_{safe_name}_{position}_面试邀请.md"
            filepath = os.path.join(output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(email['email_content'])
            
            saved_files.append(filepath)
        
        print(f"✅ 已生成 {len(saved_files)} 个Markdown邮件文件到目录: {output_dir}")
        return saved_files, output_dir


def demo_usage():
    """演示如何使用邮件生成器"""
    # 创建邮件生成器实例
    email_generator = InterviewEmailGenerator()
    
    # 示例候选人信息（模拟从飞书多维表格获取的数据）
    sample_candidate = {
        "姓名": "张三",
        "岗位": "Python开发工程师",
        "联系方式": "13800138000",
        "来源": "招聘网站"
    }
    
    # 自定义配置
    custom_config = {
        "company_name": "科技有限公司",
        "hr_name": "李HR",
        "hr_email": "hr@tech-company.com",
        "hr_phone": "400-123-4567",
        "interview_location": "公司总部A座8楼会议室",
        "interview_type": "现场面试 + 技术测试"
    }
    
    # 生成单个邮件
    print("=== 单个邮件生成示例 ===")
    email_content = email_generator.generate_interview_email(
        candidate_info=sample_candidate,
        interview_datetime="2024-01-15 10:00",
        custom_config=custom_config
    )
    print(email_content)
    
    print("\n" + "="*60 + "\n")
    
    # 批量生成邮件示例
    print("=== 批量邮件生成示例 ===")
    sample_candidates = [
        {"姓名": "张三", "岗位": "Python开发工程师"},
        {"姓名": "李四", "岗位": "前端开发工程师"},
        {"姓名": "王五", "岗位": "UI设计师"}
    ]
    
    batch_emails = email_generator.generate_batch_emails(
        candidates_list=sample_candidates,
        interview_datetime="2024-01-16 14:00",
        custom_config=custom_config
    )
    
    print(f"生成了 {len(batch_emails)} 封邮件")
    for email in batch_emails:
        print(f"- {email['candidate_name']}: {email['subject']}")
    
    # 保存到文件
    filename = email_generator.save_emails_to_file(batch_emails)
    print(f"邮件已保存到: {filename}")


if __name__ == "__main__":
    demo_usage()