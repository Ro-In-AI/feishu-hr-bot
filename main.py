#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR面试邮件自动化工具
从飞书多维表格获取候选人信息并生成面试邀请邮件
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# 导入环境变量管理
from dotenv import load_dotenv

# 导入飞书SDK
import lark_oapi as lark
from lark_oapi.api.bitable.v1 import *
from lark_oapi.api.wiki.v2 import *
from lark_oapi.api.auth.v3 import *

# 导入邮件生成器
from interview_email_generator import InterviewEmailGenerator

# 加载环境变量
load_dotenv()

def get_tenant_access_token():
    """获取tenant_access_token"""
    app_id = os.getenv("APP_ID")
    app_secret = os.getenv("APP_SECRET")
    
    if not app_id or not app_secret:
        print("❌ 请在.env文件中配置APP_ID和APP_SECRET")
        return None, None
    
    import requests
    
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal/"
    post_data = {
        "app_id": app_id,
        "app_secret": app_secret
    }
    
    try:
        response = requests.post(url, data=post_data)
        result = response.json()
        
        if result.get("code") == 0:
            print(f"✅ 成功获取 tenant_access_token")
            print(f"Token: {result['tenant_access_token'][:20]}...")
            print(f"过期时间: {result['expire']} 秒")
            
            # 创建client
            client = lark.Client.builder().app_id(app_id).app_secret(app_secret).build()
            return result["tenant_access_token"], client
        else:
            print(f"❌ 获取 tenant_access_token 失败: {result}")
            return None, None
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return None, None

def get_app_token_from_wiki(client, tenant_access_token):
    """通过Wiki API获取多维表格的app_token"""
    wiki_token = os.getenv("WIKI_TOKEN")
    
    if not wiki_token:
        print("❌ 请在.env文件中配置WIKI_TOKEN")
        return None
    
    try:
        # 构造请求对象 - 获取wiki节点信息
        request = GetNodeSpaceRequest.builder() \
            .token(wiki_token) \
            .obj_type("wiki") \
            .build()
        
        # 发起请求 - 使用tenant_access_token
        option = lark.RequestOption.builder().tenant_access_token(tenant_access_token).build()
        response = client.wiki.v2.space.get_node(request, option)
        
        if response.success():
            print(f"✅ 成功获取Wiki节点信息")
            node_data = response.data.node
            print(f"节点类型: {node_data.obj_type}")
            print(f"节点token: {node_data.obj_token}")
            return node_data.obj_token  # 这就是app_token
        else:
            print(f"❌ 获取Wiki节点信息失败: {response.msg}")
            print(f"错误代码: {response.code}")
            return None
            
    except Exception as e:
        print(f"❌ Wiki API调用异常: {e}")
        return None

def get_candidates_with_resume_received(client, app_token, tenant_access_token):
    """获取进度为'收到简历'的候选人信息"""
    # 获取数据表列表
    request = ListAppTableRequest.builder() \
        .app_token(app_token) \
        .build()
    
    response = client.bitable.v1.app_table.list(request, lark.RequestOption.builder().tenant_access_token(tenant_access_token).build())
    
    if not response.success():
        print(f"❌ 获取数据表列表失败: {response.msg}")
        return []
    
    # 查找候选人信息表
    table_id = None
    for table in response.data.items:
        if "候选人信息表" in table.name:
            table_id = table.table_id
            print(f"✅ 找到候选人信息表: {table.name}")
            break
    
    if not table_id:
        print("❌ 未找到候选人信息表")
        return []
    
    # 构建过滤条件
    filter_condition = FilterInfo.builder() \
        .conjunction("and") \
        .conditions([
            Condition.builder()
                .field_name("流程（公式）")
                .operator("isNot")
                .value(["已结束"])
                .build(),
            Condition.builder()
                .field_name("流程（公式）")
                .operator("isNot")
                .value(["已终止"])
                .build()
        ]) \
        .build()
    
    # 获取记录
    request = SearchAppTableRecordRequest.builder() \
        .app_token(app_token) \
        .table_id(table_id) \
        .page_size(50) \
        .request_body(SearchAppTableRecordRequestBody.builder()
            .filter(filter_condition)
            .automatic_fields(False)
            .build()) \
        .build()
    
    # 发起请求
    option = lark.RequestOption.builder().tenant_access_token(tenant_access_token).build()
    response = client.bitable.v1.app_table_record.search(request, option)
    
    if not response.success():
        print(f"❌ 获取候选人记录失败: {response.msg}")
        return []
    
    candidates = []
    for record in response.data.items:
        candidate_info = {}
        for field_name, field_value in record.fields.items():
            if isinstance(field_value, list) and len(field_value) > 0:
                candidate_info[field_name] = field_value[0].get('text', str(field_value[0]))
            else:
                candidate_info[field_name] = str(field_value) if field_value else ""
        
        candidates.append(candidate_info)
    
    print(f"✅ 获取到 {len(candidates)} 位'收到简历'状态的候选人")
    return candidates

def main():
    """HR面试邮件自动化主程序"""
    print("=== HR面试邮件自动化工具 ===")
    
    try:
        # 1. 获取认证信息
        print("\n1. 获取认证信息...")
        tenant_token, client = get_tenant_access_token()
        if not tenant_token:
            return
        
        # 2. 获取多维表格信息
        print("\n2. 获取多维表格信息...")
        app_token = get_app_token_from_wiki(client, tenant_token)
        if not app_token:
            return
        
        # 3. 获取候选人数据
        print("\n3. 获取候选人数据...")
        candidates = get_candidates_with_resume_received(client, app_token, tenant_token)
        
        if not candidates:
            print("❌ 没有找到'收到简历'状态的候选人")
            return
        
        # 显示候选人信息
        print("\n📋 候选人信息:")
        for i, candidate in enumerate(candidates, 1):
            name = candidate.get('候选人姓名', '未知')
            position = candidate.get('应聘岗位', '未知')
            print(f"   {i}. {name} - {position}")
        
        # 4. 生成面试邮件
        print("\n4. 生成面试邮件...")
        email_generator = InterviewEmailGenerator()
        
        # 从环境变量读取邮件配置
        email_config = {
            "company_name": os.getenv("COMPANY_NAME", "创新科技有限公司"),
            "hr_name": os.getenv("HR_NAME", "张HR"),
            "hr_email": os.getenv("HR_EMAIL", "hr@innovation-tech.com"),
            "hr_phone": os.getenv("HR_PHONE", "400-888-9999"),
            "interview_location": os.getenv("INTERVIEW_LOCATION", "公司总部创新大厦15楼面试室"),
            "interview_type": "现场面试 + 在线技术测试",
            "interview_duration": "1.5小时",
            "interview_agenda": "• 自我介绍与背景了解（10分钟）\n• 专业技能评估（40分钟）\n• 项目经验深度交流（30分钟）\n• 公司文化介绍（5分钟）\n• Q&A环节（5分钟）",
            "required_materials": "• 身份证原件及复印件\n• 学历学位证书原件\n• 近期工作证明或离职证明\n• 个人作品集或项目案例\n• 一寸免冠照片2张"
        }
        
        # 设置面试时间（3天后上午10点）
        interview_time = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d 10:00")
        print(f"📅 计划面试时间: {interview_time}")
        
        # 生成普通格式邮件
        emails = email_generator.generate_batch_emails(
            candidates_list=candidates,
            interview_datetime=interview_time,
            custom_config=email_config
        )
        
        # 生成Markdown格式邮件
        markdown_emails = email_generator.generate_batch_emails_markdown(
            candidates_list=candidates,
            interview_datetime=interview_time,
            custom_config=email_config
        )
        
        print(f"✅ 成功生成 {len(emails)} 封面试邀请邮件（普通格式 + Markdown格式）")
        
        # 5. 预览邮件内容
        print("\n5. 预览邮件内容...")
        
        # 预览第一封普通邮件
        if emails:
            email = emails[0]
            print(f"\n--- 普通格式邮件预览: {email['candidate_name']} ---")
            print(f"主题: {email['subject']}")
            print("\n内容:")
            print(email['email_content'])
            print("-" * 60)
        
        # 预览第一封Markdown邮件
        if markdown_emails:
            md_email = markdown_emails[0]
            print(f"\n--- Markdown格式邮件预览: {md_email['candidate_name']} ---")
            print(md_email['email_content'][:500] + "..." if len(md_email['email_content']) > 500 else md_email['email_content'])
            print("-" * 60)
            
            if len(emails) > 1:
                print(f"\n... 还有 {len(emails) - 1} 封邮件")
        
        # 6. 保存邮件到文件
        print("\n6. 保存邮件到文件...")
        
        # 保存普通格式邮件
        filename = email_generator.save_emails_to_file(emails)
        
        # 保存Markdown格式邮件
        saved_files, output_dir = email_generator.save_emails_to_markdown_files(markdown_emails)
        
        print("\n🎉 HR面试邮件自动化测试完成！")
        
        print(f"\n📊 统计信息:")
        print(f"   - 候选人总数: {len(candidates)}")
        print(f"   - 生成邮件数: {len(emails)}")
        print(f"   - 普通格式邮件保存位置: {filename}")
        print(f"   - Markdown邮件保存目录: {output_dir}")
        print(f"   - Markdown文件数量: {len(saved_files)}")
        
        print("\n📧 您可以复制邮件内容发送给候选人，或导入到邮件系统中批量发送。")
        print(f"📁 Markdown文件可以直接在支持Markdown的编辑器中查看和编辑。")
        
    except Exception as e:
        print(f"❌ 执行过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()