# HR面试邮件自动化工具

一个简单的HR面试邮件自动化生成工具，从飞书多维表格获取候选人信息并生成面试邀请邮件。

## 项目结构

```
feishu-hr-bot/
├── main.py                    # 主程序入口
├── interview_email_generator.py # 邮件生成器
├── requirements.txt            # 项目依赖
├── .env.example               # 环境变量配置模板
├── .gitignore                 # Git忽略文件
├── README.md                  # 项目说明
└── LICENSE                    # 许可证
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 文件为 `.env`：

```bash
cp .env.example .env
```

然后编辑 `.env` 文件，填入您的飞书应用信息：

```env
APP_ID=your_app_id_here
APP_SECRET=your_app_secret_here
WIKI_TOKEN=your_wiki_token_here

# 可选：自定义公司信息
COMPANY_NAME=您的公司名称
HR_NAME=HR姓名
HR_EMAIL=hr@yourcompany.com
HR_PHONE=联系电话
INTERVIEW_LOCATION=面试地点
```

### 3. 运行程序

```bash
python main.py
```

## 功能特性

- ✅ 从飞书多维表格自动获取候选人信息
- ✅ 生成个性化面试邀请邮件
- ✅ 支持批量处理
- ✅ 支持Markdown格式输出
- ✅ 自动保存邮件到文件

## 输出文件

程序运行后会生成：
- `interview_emails_[时间戳].txt` - 普通格式邮件
- `markdown_emails_[时间戳]/` - Markdown格式邮件目录

## 注意事项

- 确保飞书应用有访问多维表格的权限
- 候选人信息表需要包含"候选人姓名"和"应聘岗位"字段
- 程序会筛选流程状态不为"已结束"或"已终止"的候选人