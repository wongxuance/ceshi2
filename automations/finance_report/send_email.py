# -*- coding: utf-8 -*-
"""
发送财经报告邮件 (通过 SMTP)
"""

import os
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import sys

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_config.json")
REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    print(f"配置已保存到 {CONFIG_FILE}")

def get_latest_report():
    if not os.path.exists(REPORT_DIR):
        return None, None
    files = [f for f in os.listdir(REPORT_DIR) if f.endswith(".html")]
    if not files:
        return None, None
    latest = max(files, key=lambda f: os.path.getmtime(os.path.join(REPORT_DIR, f)))
    path = os.path.join(REPORT_DIR, latest)
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    period = "早间" if "morning" in latest else "晚间"
    return path, html, period

def send_email(sender_email, sender_password, recipient_email, html_content, period):
    """通过 Gmail SMTP 发送邮件"""
    subject = f"📊 财经信息日报 - {period}报"
    
    msg = MIMEMultipart("alternative")
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = Header(subject, "utf-8")
    
    # 纯文本版本
    text = f"财经信息日报 {period}报\n请查看HTML格式邮件以获取完整内容。"
    msg.attach(MIMEText(text, "plain", "utf-8"))
    
    # HTML版本
    msg.attach(MIMEText(html_content, "html", "utf-8"))
    
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        return True, "发送成功"
    except Exception as e:
        return False, str(e)

def main():
    config = load_config()
    
    if not config.get("sender_email") or not config.get("sender_password"):
        print("=" * 60)
        print("需要配置邮件发送参数")
        print("=" * 60)
        sender = input("发件人邮箱 (Gmail): ").strip()
        password = input("Gmail 应用密码 (非登录密码): ").strip()
        recipient = input("收件人邮箱: ").strip()
        config = {
            "sender_email": sender,
            "sender_password": password,
            "recipient_email": recipient
        }
        save_config(config)
        print("\n配置完成！重新运行此脚本即可发送邮件。")
        return
    
    # 获取最新报告
    result = get_latest_report()
    if result[0] is None:
        print("未找到报告文件，请先运行 collect_finance_data.py")
        # 尝试生成
        print("正在生成报告...")
        sys.path.insert(0, os.path.dirname(__file__))
        from collect_finance_data import main as gen
        report_path, html = gen()
        period = "早间" if "morning" in report_path else "晚间"
    else:
        report_path, html, period = result
    
    print(f"报告文件: {report_path}")
    print(f"报告大小: {len(html)} 字符")
    print(f"发送至: {config['recipient_email']}")
    
    success, msg = send_email(
        config["sender_email"],
        config["sender_password"],
        config["recipient_email"],
        html,
        period
    )
    
    if success:
        print(f"✅ {msg}")
    else:
        print(f"❌ 发送失败: {msg}")
        print("\n常见问题:")
        print("1. 请使用 Gmail 应用密码(不是登录密码)")
        print("2. 在 https://myaccount.google.com/apppasswords 生成")
        print("3. 确保已开启 Gmail 的 IMAP 访问")

if __name__ == "__main__":
    main()
