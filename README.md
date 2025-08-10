# 飞书HR机器人

## 项目概述

这是一个基于飞书开放平台的HR自动化机器人，旨在简化面试流程管理，提高HR工作效率。

## 功能特性

1. **自动邮件发送**：读取多维表格中的面试者信息，自动发送面试通知邮件
2. **邮件回复处理**：解析面试者邮件回复，提取关键信息并更新多维表格
3. **智能通知**：通过飞书机器人通知面试官面试者基本情况
4. **自动化面试安排**：根据面试官决策自动创建面试日程和文档

## 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   飞书多维表格   │    │   邮件服务模块   │    │   飞书机器人     │
│                │    │                │    │                │
│ • 面试者信息    │◄──►│ • 邮件发送      │    │ • 消息通知      │
│ • 状态更新      │    │ • 邮件接收      │    │ • 交互处理      │
│ • 数据同步      │    │ • 内容解析      │    │ • 决策收集      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                │
                    ┌─────────────────┐
                    │   核心控制器     │
                    │                │
                    │ • 流程编排      │
                    │ • 数据处理      │
                    │ • 状态管理      │
                    │ • 错误处理      │
                    └─────────────────┘
                                │
                    ┌─────────────────┐
                    │   日程管理模块   │
                    │                │
                    │ • 面试日程创建   │
                    │ • 面试文档生成   │
                    │ • 日历同步      │
                    └─────────────────┘
```

## 技术栈

- **后端框架**：Python Flask
- **数据库**：SQLite（开发）/ PostgreSQL（生产）
- **邮件服务**：SMTP + IMAP
- **飞书SDK**：飞书开放平台Python SDK
- **任务队列**：Celery + Redis
- **部署**：Docker

## 项目结构

```
feishu-hr-bot/
├── app/
│   ├── __init__.py
│   ├── config.py                 # 配置文件
│   ├── models/                   # 数据模型
│   │   ├── __init__.py
│   │   ├── candidate.py          # 面试者模型
│   │   └── interview.py          # 面试模型
│   ├── services/                 # 业务服务层
│   │   ├── __init__.py
│   │   ├── feishu_service.py     # 飞书API服务
│   │   ├── email_service.py      # 邮件服务
│   │   ├── bitable_service.py    # 多维表格服务
│   │   └── scheduler_service.py  # 日程服务
│   ├── controllers/              # 控制器层
│   │   ├── __init__.py
│   │   ├── webhook_controller.py # Webhook处理
│   │   └── bot_controller.py     # 机器人交互
│   ├── utils/                    # 工具类
│   │   ├── __init__.py
│   │   ├── email_parser.py       # 邮件解析
│   │   ├── text_extractor.py     # 文本提取
│   │   └── validators.py         # 数据验证
│   └── tasks/                    # 异步任务
│       ├── __init__.py
│       ├── email_tasks.py        # 邮件处理任务
│       └── notification_tasks.py # 通知任务
├── tests/                        # 测试文件
├── docker/                       # Docker配置
├── docs/                         # 文档
├── requirements.txt              # Python依赖
├── docker-compose.yml            # Docker编排
├── .env.example                  # 环境变量示例
└── run.py                        # 应用入口
```

## 核心流程

### 1. 面试邮件发送流程
```
多维表格新增面试者 → 触发Webhook → 读取面试者信息 → 生成邮件内容 → 发送邮件 → 更新状态
```

### 2. 邮件回复处理流程
```
接收邮件回复 → 解析邮件内容 → 提取关键信息 → 更新多维表格 → 通知面试官
```

### 3. 面试安排流程
```
面试官确认面试 → 创建面试日程 → 生成面试文档 → 发送面试通知 → 更新面试状态
```

## 快速开始

### 环境要求
- Python 3.8+
- Redis
- 飞书开放平台应用

### 安装步骤

1. 克隆项目
```bash
git clone <repository-url>
cd feishu-hr-bot
```

2. 安装依赖
```bash
pip install -r requirements.txt
```

3. 配置环境变量
```bash
cp .env.example .env
# 编辑.env文件，填入相关配置
```

4. 启动服务
```bash
python run.py
```

## 配置说明

### 飞书配置
- `FEISHU_APP_ID`: 飞书应用ID
- `FEISHU_APP_SECRET`: 飞书应用密钥
- `FEISHU_BITABLE_APP_TOKEN`: 多维表格应用Token

### 邮件配置
- `SMTP_SERVER`: SMTP服务器地址
- `SMTP_PORT`: SMTP端口
- `EMAIL_USERNAME`: 邮箱用户名
- `EMAIL_PASSWORD`: 邮箱密码

## 部署

使用Docker Compose进行部署：

```bash
docker-compose up -d
```

## 贡献指南

1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

本项目采用MIT许可证，详见LICENSE文件。

## 联系方式

如有问题或建议，请提交Issue或联系开发团队。

## API接口文档

本项目涉及的核心API服务及其官方文档链接：

### 飞书开放平台
- **飞书开放平台官方文档**: https://open.feishu.cn/document/
- **飞书多维表格API**: https://open.feishu.cn/document/server-docs/docs/bitable-v1/
- **飞书机器人API**: https://open.feishu.cn/document/server-docs/im-v1/
- **飞书日程API**: https://open.feishu.cn/document/server-docs/calendar-v4/


#### 飞书多维表格相关
##### 记录管理（面试者信息处理）
列出记录：获取面试者列表数据 https://go.feishu.cn/s/61Y-IrQk402
新增记录：添加新面试者信息https://go.feishu.cn/s/61Y-IrQjU02
更新记录：更新面试状态、邮件发送结果等 https://go.feishu.cn/s/61Y-IrQkk02
批量更新记录：批量处理多个面试者状态 https://open.feishu.cn/document/server-docs/docs/bitable-v1/app-table-record/batch_update?appId=cli_a7a9843341351013
##### 表格结构管理
###### 数据表操作
列出数据表：获取 HR 机器人使用的数据表信息 https://go.feishu.cn/s/62nuKkQlg03
新增数据表：创建面试流程所需的数据表 https://go.feishu.cn/s/62nuKkQlw03
###### 字段管理
列出字段：获取面试者信息表的字段定义 https://go.feishu.cn/s/62nuKkQlk03
新增字段：添加自定义字段（如面试状态、邮件发送时间等）https://go.feishu.cn/s/62nuKkQl403

### 邮件服务
- **Gmail SMTP/IMAP设置**: https://support.google.com/mail/answer/7126229
- **Outlook SMTP/IMAP设置**: https://support.microsoft.com/en-us/office/pop-imap-and-smtp-settings-8361e398-8af4-4e97-b147-6c6c4ac95353
- **Python email库文档**: https://docs.python.org/3/library/email.html
- **Python smtplib文档**: https://docs.python.org/3/library/smtplib.html
- **Python imaplib文档**: https://docs.python.org/3/library/imaplib.html

### 任务队列
- **Celery官方文档**: https://docs.celeryq.dev/
- **Celery中文文档**: https://cainiaojiaocheng.com/Celery/docs/latest/getting-started/introduction
- **Redis官方文档**: https://redis.io/documentation
- **Celery+Redis配置指南**: https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html

### Web框架
- **Flask官方文档**: https://flask.palletsprojects.com/
- **Flask中文文档**: https://dormousehole.readthedocs.io/
- **Flask API参考**: https://flask.palletsprojects.com/en/3.0.x/api/
- **Flask教程**: https://flask.palletsprojects.com/en/3.0.x/tutorial/

### AI服务
- **OpenAI API官方文档**: https://platform.openai.com/docs/api-reference
- **OpenAI Python SDK**: https://github.com/openai/openai-python
- **OpenAI Chat Completions API**: https://platform.openai.com/docs/api-reference/chat
- **OpenAI API使用指南**: https://platform.openai.com/docs/guides

### 其他相关文档
- **Python官方文档**: https://docs.python.org/3/
- **Docker官方文档**: https://docs.docker.com/
- **Docker Compose文档**: https://docs.docker.com/compose/


