# Lark MCP Gateway

基于 Lark/Feishu MCP + DeepSeek 的 24/7 个人 AI 助理，部署在 VPS 上，通过飞书单聊交互。支持 Claude / OpenAI / Ollama 等任意 OpenAI 兼容 LLM。

## 架构

```
用户飞书 DM
  │
  ▼
Lark 开放平台 (open.larksuite.com)
  │  HTTPS Webhook (事件订阅)
  ▼
Caddy (:443, 自动 Let's Encrypt)
  │  反向代理
  ▼
FastAPI (:8000)
  ├── Webhook 端点 (/feishu/webhook)
  │   ├── AES-256-CBC 解密
  │   ├── SHA256 签名验证
  │   ├── URL 验证 (Challenge)
  │   └── 事件去重 (5 分钟窗口)
  ├── Bot Orchestrator (核心调度)
  │   ├── 对话历史 (内存, 1h TTL)
  │   └── 消息路由
  ├── LLM Client (OpenAI SDK)
  │   └── Tool-Use 循环
  └── Feishu MCP Client (stdio 子进程)
      └── @larksuiteoapi/lark-mcp
          └── 80+ Feishu API 工具
```

## 功能

- 飞书单聊接入，@ 机器人或 DM 直接对话
- DeepSeek API 驱动 AI 回复（可替换为 Claude / OpenAI / Ollama）
- 飞书 MCP 工具集成：消息、文档、日历、多维表格、通讯录等
- 对话历史自动管理（按 chat_id 隔离，1 小时过期）
- 事件去重（5 分钟内重复事件自动忽略）
- HTTPS 自动证书（Caddy + Let's Encrypt）
- PM2 守护进程，崩溃自动重启，开机自启

## 前置条件

| 依赖 | 版本 |
|------|------|
| Python | ≥ 3.11 |
| Node.js | ≥ 18 (供 MCP Server 运行) |
| 域名 | 需要绑定到 VPS IP |

## 快速开始

### 1. 飞书 / Lark 开放平台

1. 前往 [Lark 开放平台](https://open.larksuite.com)（国际版）或 [飞书开放平台](https://open.feishu.cn)（国内版）创建**企业自建应用**
2. 记录凭据：**App ID**、**App Secret**
3. 进入「事件订阅」页面，自设 **Encrypt Key** 和 **Verification Token**

### 2. VPS 环境

```bash
apt update && apt install -y python3 python3-pip python3-venv nodejs npm caddy
npm install -g pm2
mkdir -p /opt/feishu-bot /var/log/feishu-bot /var/log/caddy
```

### 3. 部署项目

```bash
cd /opt/feishu-bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入真实值
```

### 4. 配置 Caddy

```bash
cat > /etc/caddy/Caddyfile << EOF
your-domain.com {
    reverse_proxy 127.0.0.1:8000
}
EOF
systemctl reload caddy
```

### 5. PM2 启动

```bash
cp ecosystem.config.example.js ecosystem.config.js
# 编辑 ecosystem.config.js，替换 env 中的占位符为真实凭据
pm2 start ecosystem.config.js
pm2 save
pm2 startup systemd
```

### 6. 飞书后台配置

1. 事件订阅 → 回调地址：`https://your-domain.com/feishu/webhook`
2. 填入 Encrypt Key 和 Verification Token，保存
3. 订阅事件：`im.message.receive_v1`
4. 权限管理 → 开通所需权限（至少 `im:message`）
5. 创建版本 → 发布应用

### 7. 验证

```bash
curl https://your-domain.com/health
# → {"status":"ok"}

pm2 logs lark-mcp-gateway
```

## 环境变量

| 变量 | 说明 | 必填 |
|------|------|------|
| `FEISHU_APP_ID` | 飞书/Lark 应用 App ID | 是 |
| `FEISHU_APP_SECRET` | 飞书/Lark 应用 App Secret | 是 |
| `FEISHU_ENCRYPT_KEY` | 事件订阅 Encrypt Key | 是 |
| `FEISHU_VERIFICATION_TOKEN` | 事件订阅 Verification Token | 是 |
| `FEISHU_MCP_DOMAIN` | API 域名（Lark: `open.larksuite.com` / 飞书: `open.feishu.cn`） | 否 |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | 是 |
| `DEEPSEEK_MODEL` | 模型名（默认 `deepseek-chat`） | 否 |

## 项目结构

```
├── src/
│   ├── main.py              # FastAPI 入口，lifespan 管理
│   ├── config.py            # 配置管理（dataclass）
│   ├── webhook/
│   │   ├── router.py        # POST /feishu/webhook 端点
│   │   ├── crypto.py        # AES-256-CBC 解密 + SHA256 验签
│   │   └── models.py        # 事件数据模型
│   ├── mcp/
│   │   └── client.py        # MCP 客户端（stdio 子进程）
│   ├── claude/
│   │   ├── client.py        # LLM API 封装（OpenAI SDK）
│   │   └── prompts.py       # 系统提示词
│   └── bot/
│       ├── orchestrator.py  # 核心调度
│       └── conversation.py  # 对话历史
├── .env.example
├── ecosystem.config.example.js
├── requirements.txt
├── Caddyfile
└── README.md
```

## 切换 LLM

项目使用 OpenAI 兼容 SDK，更换模型只需修改 `src/claude/client.py` 中的 `base_url` 和 `api_key`：

```python
# Claude
from anthropic import AsyncAnthropic
client = AsyncAnthropic(api_key=...)

# OpenAI
client = AsyncOpenAI(api_key=..., base_url="https://api.openai.com/v1")

# Ollama 本地模型
client = AsyncOpenAI(api_key="ollama", base_url="http://localhost:11434/v1")
```

## 许可证

MIT
