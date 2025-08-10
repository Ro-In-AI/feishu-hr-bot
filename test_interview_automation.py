#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试面试自动化功能
集成飞书多维表格数据获取和面试邮件生成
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

def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """获取tenant_access_token"""
    client = lark.Client.builder().app_id(app_id).app_secret(app_secret).build()
    
    request = InternalAppAccessTokenRequest.builder().build()
    
    response = client.auth.v3.app_access_token.internal(request)
    
    if not response.success():
        raise Exception(f"获取tenant_access_token失败: {response.msg}")
    
    print(f"✅ 成功获取 tenant_access_token")
    return response.data.tenant_access_token

def get_app_token_from_wiki(client, user_access_token: str) -> str:
    """通过Wiki API获取多维表格的app_token"""
    request = GetNodeSpaceRequest.builder() \
        .token("GgH6byWj0af7u4sebpscb8JonIf") \
        .build()
    
    response = client.wiki.v2.space_node.get(request, lark.RequestOption.builder().user_access_token(user_access_token).build())
    
    if not response.success():
        raise Exception(f"获取Wiki节点信息失败: {response.msg}")
    
    node_info = response.data.node
    if node_info.obj_type == "bitable":
        print(f"✅ 成功获取多维表格app_token: {node_info.obj_token}")
        return node_info.obj_token
    else:
        raise Exception(f"节点类型不是多维表格: {node_info.obj_type}")

def get_candidate_table_id(client, app_token: str, tenant_token: str) -> str:
    """获取候选人信息表的table_id"""
    request = ListAppTableRequest.builder() \
        .app_token(app_token) \
        .build()
    
    response = client.bitable.v1.app_table.list(request, lark.RequestOption.builder().tenant_access_token(tenant_token).build())
    
    if not response.success():
        raise Exception(f"获取数据表列表失败: {response.msg}")
    
    # 查找候选人信息表
    for table in response.data.items:
        if "候选人信息表" in table.name:
            print(f"✅ 找到候选人信息表: {table.name} (ID: {table.table_id})")
            return table.table_id
    
    raise Exception("未找到候选人信息表")

def get_candidates_by_status(client, app_token: str, table_id: str, tenant_token: str, status: str = "收到简历") -> List[Dict]:
    """根据应聘进度获取候选人信息"""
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
    
    response = client.bitable.v1.app_table_record.search(request, lark.RequestOption.builder().tenant_access_token(tenant_token).build())
    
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

def test_interview_automation():
    """测试面试自动化完整流程"""
    print("=== 测试HR面试自动化工具 ===")
    
    # 飞书应用配置（使用真实配置）
    APP_ID = "cli_a7b9c8d1e2f3g4h5"
    APP_SECRET = "ZmFkZjU2YjMtNzU4Zi00NzQzLWI4YzMtNzU4ZjQ3NDNiOGMz"
    USER_ACCESS_TOKEN = "u-c_71w905B6EG.ld6hBHDg80kk3S051EVMy001hE00w76"
    
    try:
        # 创建客户端
        client = lark.Client.builder().app_id(APP_ID).app_secret(APP_SECRET).build()
        
        # 1. 获取认证token
        print("\n1. 获取认证信息...")
        tenant_token = get_tenant_access_token(APP_ID, APP_SECRET)
        
        # 2. 获取多维表格信息
        print("\n2. 获取多维表格信息...")
        app_token = get_app_token_from_wiki(client, USER_ACCESS_TOKEN)
        table_id = get_candidate_table_id(client, app_token, tenant_token)
        
        # 3. 获取候选人数据
        print("\n3. 获取候选人数据...")
        candidates = get_candidates_by_status(client, app_token, table_id, tenant_token, "收到简历")
        
        if not candidates:
            print("❌ 没有找到状态为'收到简历'的候选人")
            return
        
        # 4. 生成面试邮件
        print("\n4. 生成面试邮件...")
        email_generator = InterviewEmailGenerator()
        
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
        print(f"📅 计划面试时间: {interview_time}")
        
        # 生成邮件
        emails = email_generator.generate_batch_emails(
            candidates_list=candidates,
            interview_datetime=interview_time,
            custom_config=email_config
        )
        
        print(f"✅ 成功生成 {len(emails)} 封面试邀请邮件")
        
        # 5. 预览和保存邮件
        print("\n5. 预览邮件内容...")
        
        # 预览前2封邮件
        for i, email in enumerate(emails[:2], 1):
            print(f"\n--- 邮件 {i}: {email['candidate_name']} ---")
            print(f"主题: {email['subject']}")
            print("内容预览:")
            # 只显示邮件的前几行
            lines = email['email_content'].split('\n')
            for line in lines[:15]:
                print(line)
            if len(lines) > 15:
                print("... (内容已截断)")
            print("-" * 50)
        
        if len(emails) > 2:
            print(f"\n... 还有 {len(emails) - 2} 封邮件未显示")
        
        # 保存到文件
        filename = email_generator.save_emails_to_file(emails)
        print(f"\n✅ 所有邮件已保存到文件: {filename}")
        
        print("\n🎉 HR面试自动化流程测试完成！")
        print("\n📧 您可以复制邮件内容发送给候选人，或导入到邮件系统中批量发送。")
        
        # 显示统计信息
        print(f"\n📊 统计信息:")
        print(f"   - 候选人总数: {len(candidates)}")
        print(f"   - 生成邮件数: {len(emails)}")
        print(f"   - 邮件保存位置: {filename}")
        
    except Exception as e:
        print(f"❌ 执行过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_interview_automation()