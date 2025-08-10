#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR面试自动化工具
集成飞书多维表格数据获取和面试邮件生成功能
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# 导入飞书SDK
import lark_oapi as lark
from lark_oapi.api.bitable.v1 import *
from lark_oapi.api.wiki.v2 import *
from lark_oapi.api.auth.v3 import *

# 导入邮件生成器
from interview_email_generator import InterviewEmailGenerator

class HRInterviewAutomation:
    """HR面试自动化工具类"""
    
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.client = lark.Client.builder().app_id(app_id).app_secret(app_secret).build()
        self.email_generator = InterviewEmailGenerator()
        
        # 硬编码的user_access_token（实际使用时应该通过OAuth获取）
        self.user_access_token = "u-c_71w905B6EG.ld6hBHDg80kk3S051EVMy001hE00w76"
        
        # 缓存
        self.tenant_access_token = None
        self.app_token = None
        self.table_id = None
    
    def get_tenant_access_token(self) -> str:
        """获取tenant_access_token"""
        if self.tenant_access_token:
            return self.tenant_access_token
            
        request = InternalAppAccessTokenRequest.builder() \
            .app_id(self.app_id) \
            .app_secret(self.app_secret) \
            .build()
        
        response = self.client.auth.v3.app_access_token.internal(request)
        
        if not response.success():
            raise Exception(f"获取tenant_access_token失败: {response.msg}")
        
        self.tenant_access_token = response.data.tenant_access_token
        print(f"✅ 成功获取 tenant_access_token")
        return self.tenant_access_token
    
    def get_app_token_from_wiki(self) -> str:
        """通过Wiki API获取多维表格的app_token"""
        if self.app_token:
            return self.app_token
            
        # 使用user_access_token获取Wiki节点信息
        request = GetNodeSpaceRequest.builder() \
            .token("GgH6byWj0af7u4sebpscb8JonIf") \
            .build()
        
        response = self.client.wiki.v2.space_node.get(request, lark.RequestOption.builder().user_access_token(self.user_access_token).build())
        
        if not response.success():
            raise Exception(f"获取Wiki节点信息失败: {response.msg}")
        
        node_info = response.data.node
        if node_info.obj_type == "bitable":
            self.app_token = node_info.obj_token
            print(f"✅ 成功获取多维表格app_token: {self.app_token}")
            return self.app_token
        else:
            raise Exception(f"节点类型不是多维表格: {node_info.obj_type}")
    
    def get_candidate_table_id(self) -> str:
        """获取候选人信息表的table_id"""
        if self.table_id:
            return self.table_id
            
        app_token = self.get_app_token_from_wiki()
        tenant_token = self.get_tenant_access_token()
        
        request = ListAppTableRequest.builder() \
            .app_token(app_token) \
            .build()
        
        response = self.client.bitable.v1.app_table.list(request, lark.RequestOption.builder().tenant_access_token(tenant_token).build())
        
        if not response.success():
            raise Exception(f"获取数据表列表失败: {response.msg}")
        
        # 查找候选人信息表
        for table in response.data.items:
            if "候选人信息表" in table.name:
                self.table_id = table.table_id
                print(f"✅ 找到候选人信息表: {table.name} (ID: {self.table_id})")
                return self.table_id
        
        raise Exception("未找到候选人信息表")
    
    def get_candidates_by_status(self, status: str = "收到简历") -> List[Dict]:
        """根据应聘进度获取候选人信息"""
        app_token = self.get_app_token_from_wiki()
        table_id = self.get_candidate_table_id()
        tenant_token = self.get_tenant_access_token()
        
        # 构建过滤条件
        filter_condition = FilterInfo.builder() \
            .conjunction("and") \
            .conditions([Condition.builder()
                .field_name("应聘进度")
                .operator("is")
                .value([status])
                .build()]) \
            .build()
        
        request = SearchAppTableRecordRequest.builder() \
            .app_token(app_token) \
            .table_id(table_id) \
            .page_size(100) \
            .filter(filter_condition) \
            .build()
        
        response = self.client.bitable.v1.app_table_record.search(request, lark.RequestOption.builder().tenant_access_token(tenant_token).build())
        
        if not response.success():
            raise Exception(f"获取候选人记录失败: {response.msg}")
        
        candidates = []
        for record in response.data.items:
            candidate_info = {}
            for field_name, field_value in record.fields.items():
                if isinstance(field_value, list) and len(field_value) > 0:
                    candidate_info[field_name] = field_value[0].get('text', str(field_value[0]))
                else:
                    candidate_info[field_name] = str(field_value) if field_value else ""
            
            candidates.append(candidate_info)
        
        print(f"✅ 获取到 {len(candidates)} 位状态为'{status}'的候选人")
        return candidates
    
    def generate_interview_emails_for_candidates(self, 
                                               status: str = "收到简历",
                                               interview_datetime: str = None,
                                               custom_config: Dict = None) -> List[Dict]:
        """为指定状态的候选人生成面试邮件"""
        # 获取候选人信息
        candidates = self.get_candidates_by_status(status)
        
        if not candidates:
            print(f"❌ 没有找到状态为'{status}'的候选人")
            return []
        
        # 生成邮件
        emails = self.email_generator.generate_batch_emails(
            candidates_list=candidates,
            interview_datetime=interview_datetime,
            custom_config=custom_config
        )
        
        print(f"✅ 成功生成 {len(emails)} 封面试邀请邮件")
        return emails
    
    def save_and_preview_emails(self, emails: List[Dict], save_to_file: bool = True) -> Optional[str]:
        """保存并预览邮件"""
        if not emails:
            print("❌ 没有邮件需要保存")
            return None
        
        # 预览前3封邮件
        print("\n=== 邮件预览 (前3封) ===")
        for i, email in enumerate(emails[:3], 1):
            print(f"\n--- 邮件 {i}: {email['candidate_name']} ---")
            print(f"主题: {email['subject']}")
            print("内容预览:")
            # 只显示邮件的前几行
            lines = email['email_content'].split('\n')
            for line in lines[:10]:
                print(line)
            if len(lines) > 10:
                print("... (内容已截断)")
            print("-" * 50)
        
        if len(emails) > 3:
            print(f"\n... 还有 {len(emails) - 3} 封邮件未显示")
        
        # 保存到文件
        filename = None
        if save_to_file:
            filename = self.email_generator.save_emails_to_file(emails)
        
        return filename


def main():
    """主函数 - 演示完整的HR面试自动化流程"""
    print("=== HR面试自动化工具 ===")
    
    # 飞书应用配置（需要替换为实际的app_id和app_secret）
    APP_ID = "cli_a7b9c8d1e2f3g4h5"
    APP_SECRET = "your_app_secret_here"
    
    try:
        # 创建自动化工具实例
        hr_tool = HRInterviewAutomation(APP_ID, APP_SECRET)
        
        # 自定义邮件配置
        email_config = {
            "company_name": "创新科技有限公司",
            "hr_name": "张HR",
            "hr_email": "hr@innovation-tech.com",
            "hr_phone": "400-888-9999",
            "interview_location": "公司总部创新大厦15楼面试室",
            "interview_type": "现场面试 + 在线技术测试",
            "interview_duration": "1.5小时",
            "interview_agenda": "• 自我介绍与背景了解（10分钟）\n• 专业技能评估（40分钟）\n• 项目经验深度交流（30分钟）\n• 公司文化介绍（5分钟）\n• Q&A环节（5分钟）",
            "required_materials": "• 身份证原件及复印件\n• 学历学位证书原件\n• 近期工作证明或离职证明\n• 个人作品集或项目案例\n• 一寸免冠照片2张"
        }
        
        # 设置面试时间（3天后上午10点）
        interview_time = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d 10:00")
        
        print(f"\n📅 计划面试时间: {interview_time}")
        print("\n🔍 正在获取'收到简历'状态的候选人...")
        
        # 生成面试邮件
        emails = hr_tool.generate_interview_emails_for_candidates(
            status="收到简历",
            interview_datetime=interview_time,
            custom_config=email_config
        )
        
        # 保存并预览邮件
        filename = hr_tool.save_and_preview_emails(emails, save_to_file=True)
        
        if filename:
            print(f"\n✅ 所有邮件已保存到文件: {filename}")
            print("\n📧 您可以复制邮件内容发送给候选人，或导入到邮件系统中批量发送。")
        
        print("\n🎉 HR面试自动化流程完成！")
        
    except Exception as e:
        print(f"❌ 执行过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()