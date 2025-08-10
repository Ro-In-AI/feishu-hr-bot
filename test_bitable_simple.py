import json
import lark_oapi as lark
from lark_oapi.api.bitable.v1 import *
from lark_oapi.api.wiki.v2 import *
import requests

# 应用凭证
APP_ID = "cli_a8128bb2d4b9d01c"
APP_SECRET = "5CpHFEYROS9T663MJYX4NcaOpcyjC87I"

def get_tenant_access_token():
    """
    获取 tenant_access_token
    """
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal/"
    post_data = {
        "app_id": APP_ID,
        "app_secret": APP_SECRET
    }
    
    try:
        response = requests.post(url, data=post_data)
        result = response.json()
        
        if result.get("code") == 0:
            print(f"✅ 成功获取 tenant_access_token")
            print(f"Token: {result['tenant_access_token'][:20]}...")
            print(f"过期时间: {result['expire']} 秒")
            return result["tenant_access_token"]
        else:
            print(f"❌ 获取 tenant_access_token 失败: {result}")
            return None
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return None

def get_app_token_from_wiki():
    """
    通过Wiki API获取多维表格的app_token
    使用user_access_token进行认证
    """
    print("\n2. 通过Wiki API获取多维表格app_token...")
    
    # 使用已有的user_access_token
    user_access_token = "u-c_71w905B6EG.ld6hBHDg80kk3S051EVMy001hE00w76"
    
    # 创建client
    client = lark.Client.builder() \
        .enable_set_token(True) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    try:
        # 构造请求对象 - 获取wiki节点信息
        request = GetNodeSpaceRequest.builder() \
            .token("E9ktwTrxZikpLRkZA5Gczc3mnAb") \
            .obj_type("wiki") \
            .build()
        
        # 发起请求 - 使用user_access_token
        option = lark.RequestOption.builder().user_access_token(user_access_token).build()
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

def test_with_manual_app_token():
    """
    使用手动输入的app_token进行测试
    """
    print("\n2. 手动输入app_token进行测试...")
    print("\n由于wiki权限问题，我们先用手动方式测试多维表格功能")
    
    # 让用户手动输入app_token
    manual_token = input("\n请输入多维表格的app_token (或按回车跳过): ").strip()
    
    if not manual_token:
        print("\n⏭️  跳过手动测试")
        return None
    
    return manual_token

def test_read_bitable_data(app_token):
    """
    测试读取多维表格数据
    """
    if not app_token:
        print("\n⏭️  跳过多维表格数据读取测试")
        return None
        
    print("\n3. 测试读取多维表格数据...")
    
    # 获取访问令牌
    tenant_token = get_tenant_access_token()
    if not tenant_token:
        return None
    
    # 创建client
    client = lark.Client.builder() \
        .enable_set_token(True) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    try:
        # 先获取多维表格的基本信息
        request = GetAppRequest.builder().app_token(app_token).build()
        option = lark.RequestOption.builder().tenant_access_token(tenant_token).build()
        
        response = client.bitable.v1.app.get(request, option)
        
        if response.success():
            print(f"✅ 成功获取多维表格信息")
            print(f"表格名称: {response.data.app.name}")
            print(f"App Token: {app_token}")
            
            # 接下来可以尝试获取表格列表
            print("\n尝试获取数据表列表...")
            from lark_oapi.api.bitable.v1 import ListAppTableRequest
            
            table_request = ListAppTableRequest.builder().app_token(app_token).build()
            table_response = client.bitable.v1.app_table.list(table_request, option)
            
            if table_response.success():
                print(f"✅ 成功获取数据表列表")
                tables = table_response.data.items
                for i, table in enumerate(tables):
                    print(f"  表格 {i+1}: {table.name} (ID: {table.table_id})")
                
                # 选择要读取的表格
                if len(tables) > 1:
                    print(f"\n请选择要读取的表格 (1-{len(tables)}): ", end="")
                    try:
                        choice = int(input().strip()) - 1
                        if 0 <= choice < len(tables):
                            selected_table = tables[choice]
                        else:
                            print("选择无效，使用第一个表格")
                            selected_table = tables[0]
                    except (ValueError, IndexError):
                        print("输入无效，使用第一个表格")
                        selected_table = tables[0]
                else:
                    selected_table = tables[0]
                
                print(f"\n选择的表格: {selected_table.name} (ID: {selected_table.table_id})")
                return app_token, selected_table.table_id
            else:
                print(f"❌ 获取数据表列表失败: {table_response.msg}")
                return app_token, None
        else:
            print(f"❌ 获取多维表格信息失败: {response.msg}")
            print(f"错误代码: {response.code}")
            return None, None
            
    except Exception as e:
        print(f"❌ 读取多维表格异常: {e}")
        return None, None

def test_read_table_records(app_token, table_id):
    """
    测试读取表格记录
    """
    if not app_token or not table_id:
        print("\n⏭️  跳过记录读取测试")
        return
        
    print("\n4. 测试读取表格记录...")
    
    # 获取访问令牌
    tenant_token = get_tenant_access_token()
    if not tenant_token:
        return
    
    # 创建client
    client = lark.Client.builder() \
        .enable_set_token(True) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    try:
        # 构造搜索记录的请求
        from lark_oapi.api.bitable.v1 import SearchAppTableRecordRequest, SearchAppTableRecordRequestBody
        
        request = SearchAppTableRecordRequest.builder() \
            .app_token(app_token) \
            .table_id(table_id) \
            .page_size(10) \
            .request_body(SearchAppTableRecordRequestBody.builder()
                .automatic_fields(False)
                .build()) \
            .build()
        
        # 发起请求
        option = lark.RequestOption.builder().tenant_access_token(tenant_token).build()
        response = client.bitable.v1.app_table_record.search(request, option)
        
        if response.success():
            print(f"✅ 成功读取表格记录")
            records = response.data.items
            print(f"总记录数: {response.data.total}")
            print(f"当前页记录数: {len(records)}")
            
            # 显示前几条记录
            for i, record in enumerate(records[:5]):
                print(f"\n记录 {i+1}:")
                print(f"  记录ID: {record.record_id}")
                print(f"  字段数据:")
                for field_name, field_value in record.fields.items():
                    # 简化显示，避免过长的输出
                    if isinstance(field_value, str) and len(field_value) > 50:
                        display_value = field_value[:50] + "..."
                    else:
                        display_value = field_value
                    print(f"    {field_name}: {display_value}")
            
            if len(records) > 5:
                print(f"\n... 还有 {len(records) - 5} 条记录未显示")
                
            return True
        else:
            print(f"❌ 读取表格记录失败: {response.msg}")
            print(f"错误代码: {response.code}")
            return False
            
    except Exception as e:
        print(f"❌ 读取表格记录异常: {e}")
        return False

def get_candidates_with_resume_received():
    """
    获取候选人信息表中进度为"收到简历"的记录
    """
    print("=== 获取进度为'收到简历'的候选人信息 ===")
    
    # 第一步：获取访问令牌
    tenant_token = get_tenant_access_token()
    if not tenant_token:
        return None
    
    print("\n✅ 基础认证测试通过！")
    
    # 第二步：获取app_token
    app_token = get_app_token_from_wiki()
    if not app_token:
        app_token = test_with_manual_app_token()
    
    if not app_token:
        print(f"\n⚠️  未能获取到app_token，无法继续")
        return None
    
    # 第三步：读取候选人信息表中"收到简历"状态的记录
    candidate_table_id = "tblKW2ciZ4sw5ShB"  # 候选人信息表的固定ID
    
    print(f"\n正在读取进度为'收到简历'的候选人记录...")
    
    # 创建client
    client = lark.Client.builder() \
        .enable_set_token(True) \
        .log_level(lark.LogLevel.INFO) \
        .build()
    
    try:
        # 构造搜索记录的请求，添加过滤条件
        from lark_oapi.api.bitable.v1 import SearchAppTableRecordRequest, SearchAppTableRecordRequestBody, FilterInfo, Condition
        
        # 设置过滤条件：应聘进度等于"收到简历"
        filter_condition = FilterInfo.builder() \
            .conjunction("and") \
            .conditions([Condition.builder()
                .field_name("应聘进度")
                .operator("is")
                .value(["收到简历"])
                .build()
            ]) \
            .build()
        
        request = SearchAppTableRecordRequest.builder() \
            .app_token(app_token) \
            .table_id(candidate_table_id) \
            .page_size(50) \
            .request_body(SearchAppTableRecordRequestBody.builder()
                .filter(filter_condition)
                .automatic_fields(False)
                .build()) \
            .build()
        
        # 发起请求
        option = lark.RequestOption.builder().tenant_access_token(tenant_token).build()
        response = client.bitable.v1.app_table_record.search(request, option)
        
        if response.success():
            print(f"✅ 成功获取'收到简历'状态的候选人记录")
            records = response.data.items
            print(f"收到简历状态的候选人总数: {len(records)}")
            
            # 显示所有"收到简历"状态的候选人
            for i, record in enumerate(records):
                print(f"\n候选人 {i+1}:")
                fields = record.fields
                
                # 提取关键信息
                name = fields.get('候选人姓名', [{}])[0].get('text', '未知') if fields.get('候选人姓名') else '未知'
                position = fields.get('应聘岗位', '未知')
                progress = fields.get('应聘进度', '未知')
                contact = fields.get('联系方式', [{}])[0].get('text', '未知') if fields.get('联系方式') else '未知'
                source = fields.get('来源', '未知')
                candidate_id = fields.get('候选人编号', '未知')
                
                print(f"  编号: {candidate_id}")
                print(f"  姓名: {name}")
                print(f"  岗位: {position}")
                print(f"  进度: {progress}")
                print(f"  联系方式: {contact}")
                print(f"  来源: {source}")
            
            return records
        else:
            print(f"❌ 获取候选人记录失败: {response.msg}")
            print(f"错误代码: {response.code}")
            return None
            
    except Exception as e:
        print(f"❌ 获取候选人记录异常: {e}")
        return None

def test_bitable_basic():
    """
    测试多维表格基本功能
    """
    print("=== 飞书多维表格 API 测试 ===")
    
    # 第一步：获取 tenant_access_token
    print("\n1. 获取访问令牌...")
    tenant_token = get_tenant_access_token()
    
    if not tenant_token:
        print("❌ 无法获取访问令牌，测试终止")
        return
    
    print("\n✅ 基础认证测试通过！")
    
    # 第二步：尝试通过Wiki API获取多维表格app_token
    app_token = get_app_token_from_wiki()
    
    # 如果wiki方式失败，使用手动输入方式
    if not app_token:
        app_token = test_with_manual_app_token()
    
    # 第三步：测试读取多维表格数据
    if app_token:
        app_token, table_id = test_read_bitable_data(app_token)
        if app_token and table_id:
            print(f"\n✅ 多维表格基础测试成功！")
            print(f"App Token: {app_token}")
            print(f"Table ID: {table_id}")
            
            # 第四步：测试读取具体记录
            success = test_read_table_records(app_token, table_id)
            if success:
                print(f"\n🎉 完整的多维表格读取测试成功！")
                print(f"\n现在你已经可以:")
                print(f"1. 获取tenant_access_token")
                print(f"2. 获取多维表格app_token")
                print(f"3. 读取表格列表")
                print(f"4. 读取表格记录数据")
    else:
        print(f"\n⚠️  未能获取到app_token，无法继续测试")
    
    return tenant_token, app_token

if __name__ == "__main__":
    # 直接获取进度为"收到简历"的候选人信息
    get_candidates_with_resume_received()