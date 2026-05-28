  module.exports = {
    apps: [{
      name: "feishu-bot",
      script: ".venv/bin/uvicorn",
      args: "src.main:app --host 127.0.0.1 --port 8000",
      cwd: "/opt/feishu-bot",
      interpreter: "/opt/feishu-bot/.venv/bin/python3",
      env: {
        "FEISHU_APP_ID": "cli_xxxxxxxxxxxx",
        "FEISHU_APP_SECRET": "xxxxxxxxxxxxxxxxxxxxxx",
        "FEISHU_ENCRYPT_KEY": "xxxxxxxxxxxxxxxxxxxxxx",
        "FEISHU_VERIFICATION_TOKEN": "xxxxxxxxxxxxxxxxxxxxxx",
        "DEEPSEEK_API_KEY": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "FEISHU_MCP_DOMAIN": "https://open.feishu.cn",
        "PYTHONPATH": "/opt/feishu-bot",
      },
      autorestart: true,
      restart_delay: 5000,
      error_file: "/var/log/feishu-bot/error.log",
      out_file: "/var/log/feishu-bot/output.log",
      merge_logs: true,
      log_date_format: "YYYY-MM-DD HH:mm:ss Z",
      watch: false,
    }]
  };
