# -*- coding: utf-8 -*-
"""
财经信息自动化 - 主入口脚本
供 Windows 任务计划程序调用
"""
import os
import sys
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "email_config.json")
REPORT_DIR = os.path.join(SCRIPT_DIR, "reports")

def get_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def generate_report():
    """生成财经报告"""
    sys.path.insert(0, SCRIPT_DIR)
    from collect_finance_data import main as gen
    return gen()

def send_via_smtp(sender, password, recipient, html, period):
    subject = f"=F0=9F=93=8A =B2=C6=BE=AD=D0=C5=CF=A2=C8=D5=B1=A8 - {period}=B1=A8"
    # Use proper subject
    msg = MIMEMultipart("alternative")
    msg["From"] = sender
    msg["To"] = recipient
    msg["Subject"] = Header(f"财经信息日报 - {period}报", "utf-8")
    msg.attach(MIMEText("请查看HTML格式邮件", "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender, password)
    server.sendmail(sender, recipient, msg.as_string())
    server.quit()
    return True

def main():
    print("=" * 50)
    print("财经信息自动化 - 启动")
    print("=" * 50)
    
    # 1. 生成报告
    report_path, html = generate_report()
    print(f"[OK] 报告生成: {report_path}")
    
    # 2. 发送邮件
    config = get_config()
    if not config.get("sender_email") or not config.get("sender_password"):
        print("[SKIP] 邮件未配置，跳过发送")
        print(f"报告已保存至: {report_path}")
        return
    
    period = "早间" if "morning" in report_path else "晚间"
    try:
        send_via_smtp(
            config["sender_email"],
            config["sender_password"],
            config.get("recipient_email", config["sender_email"]),
            html,
            period
        )
        print(f"[OK] 邮件已发送至 {config['recipient_email']}")
    except Exception as e:
        print(f"[ERROR] 邮件发送失败: {e}")
    
    print("=" * 50)

if __name__ == "__main__":
    main()
