# HR面试邮件自动化工具

这是一个基于飞书多维表格的HR面试邮件自动化生成工具，能够自动从飞书多维表格中获取候选人信息，并生成个性化的面试邀请邮件。

## 功能特性

✅ **飞书多维表格集成**
- 自动获取飞书认证token
- 通过Wiki API获取多维表格信息
- 支持按应聘进度筛选候选人

✅ **智能邮件生成**
- 基于模板自动生成个性化邮件
- 支持批量生成多封邮件
- 可自定义公司信息和面试安排

✅ **灵活配置**
- 可自定义邮件模板
- 支持设置面试时间和地点
- 可配置HR联系方式

## 文件说明

### 核心文件

1. **`interview_email_generator.py`** - 邮件生成器核心类
   - `InterviewEmailGenerator` 类：负责邮件模板和生成逻辑
   - 支持单个和批量邮件生成
   - 可保存邮件到文件

2. **`test_email_integration.py`** - 完整集成测试
   - 集成飞书API和邮件生成功能
   - 演示完整的自动化流程
   - 包含错误处理和日志输出

3. **`hr_interview_automation.py`** - 封装的自动化工具类
   - `HRInterviewAutomation` 类：完整的自动化解决方案
   - 更高级的封装和配置选项

### 基础文件

4. **`test_bitable_simple.py`** - 飞书多维表格基础功能
   - 基础的飞书API调用
   - 候选人信息获取功能

5. **`get_wiki_token.py`** - Wiki API示例
   - Wiki节点信息获取示例

## 快速开始

### 1. 环境准备

确保已安装飞书SDK：
```bash
pip install lark-oapi
```

### 2. 配置飞书应用

在代码中配置您的飞书应用信息：
```python
APP_ID = "your_app_id"
APP_SECRET = "your_app_secret"
USER_ACCESS_TOKEN = "your_user_access_token"
```

### 3. 运行测试

#### 基础邮件生成测试
```bash
python interview_email_generator.py
```

#### 完整集成测试
```bash
python test_email_integration.py
```

## 使用示例

### 1. 基础邮件生成

```python
from interview_email_generator import InterviewEmailGenerator

# 创建邮件生成器
email_generator = InterviewEmailGenerator()

# 候选人信息
candidate_info = {
    "姓名": "张三",
    "岗位": "Python开发工程师"
}

# 生成邮件
email_content = email_generator.generate_interview_email(
    candidate_info=candidate_info,
    interview_datetime="2024-01-15 10:00"
)

print(email_content)
```

### 2. 批量邮件生成

```python
# 候选人列表
candidates = [
    {"姓名": "张三", "岗位": "Python开发工程师"},
    {"姓名": "李四", "岗位": "前端开发工程师"}
]

# 批量生成邮件
emails = email_generator.generate_batch_emails(
    candidates_list=candidates,
    interview_datetime="2024-01-16 14:00"
)

# 保存到文件
filename = email_generator.save_emails_to_file(emails)
```

### 3. 自定义配置

```python
# 自定义邮件配置
custom_config = {
    "company_name": "创新科技有限公司",
    "hr_name": "张HR",
    "hr_email": "hr@innovation-tech.com",
    "hr_phone": "400-888-9999",
    "interview_location": "公司总部15楼面试室",
    "interview_type": "现场面试 + 技术测试",
    "interview_duration": "1.5小时"
}

# 使用自定义配置生成邮件
email_content = email_generator.generate_interview_email(
    candidate_info=candidate_info,
    custom_config=custom_config
)
```

## 邮件模板

默认邮件模板包含以下内容：
- 个性化称呼
- 面试时间和地点
- 面试流程安排
- 需要准备的材料
- HR联系方式
- 公司信息

### 模板变量

- `{company_name}` - 公司名称
- `{candidate_name}` - 候选人姓名
- `{position}` - 应聘岗位
- `{interview_date}` - 面试日期
- `{interview_time}` - 面试时间
- `{interview_location}` - 面试地点
- `{hr_name}` - HR姓名
- `{hr_email}` - HR邮箱
- `{hr_phone}` - HR电话

## 工作流程

1. **认证** - 获取飞书tenant_access_token
2. **获取数据** - 通过Wiki API获取多维表格app_token
3. **筛选候选人** - 根据应聘进度筛选候选人
4. **生成邮件** - 使用模板生成个性化邮件
5. **保存输出** - 将邮件保存到文件或直接使用

## 注意事项

1. **权限配置**
   - 确保飞书应用有访问多维表格的权限
   - user_access_token需要有Wiki节点访问权限

2. **数据格式**
   - 多维表格中需要有"候选人信息表"
   - 表格需要包含"姓名"、"岗位"、"应聘进度"等字段

3. **错误处理**
   - 代码包含完整的错误处理逻辑
   - 会输出详细的执行日志

## 扩展功能

### 可以进一步开发的功能

- 邮件自动发送（集成SMTP）
- 面试时间智能调度
- 候选人回复处理
- 面试结果跟踪
- 多语言邮件模板
- 微信/短信通知

## 技术栈

- **飞书开放平台** - 数据源和认证
- **Python** - 主要开发语言
- **lark-oapi** - 飞书官方SDK
- **requests** - HTTP请求库

## 联系支持

如有问题或建议，请查看代码注释或联系开发团队。