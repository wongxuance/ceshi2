# -*- coding: utf-8 -*-
"""
财经自动化 - 邮件配置工具
"""
import json, os, sys

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_config.json")

def main():
    config = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)

    print("=" * 55)
    print("  财经信息自动化 - 邮件配置")
    print("=" * 55)
    print("")

    # 获取邮箱
    default_email = config.get("sender_email", "wongxuance@gmail.com")
    sender = input(f"发件人邮箱 [{default_email}]: ").strip()
    if not sender:
        sender = default_email

    # 获取应用密码
    print("")
    print("需要 Gmail 应用密码（16位字母，不含空格）")
    print("获取方式: https://myaccount.google.com/apppasswords")
    print("（如果看不到此选项，先开启两步验证）")
    print("")
    password = input("应用密码: ").strip()

    # 获取收件人
    default_recipient = config.get("recipient_email", sender)
    recipient = input(f"收件人邮箱 [{default_recipient}]: ").strip()
    if not recipient:
        recipient = default_recipient

    # 保存配置
    config["sender_email"] = sender
    config["sender_password"] = password
    config["recipient_email"] = recipient

    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print("")
    print("✅ 配置已保存！")
    print("")

    # 测试发送
    test = input("是否立即发送测试邮件？(y/n): ").strip().lower()
    if test == "y":
        sys.path.insert(0, os.path.dirname(__file__))
        from run_automation import generate_report, send_via_smtp
        html_path, html = generate_report()
        period = "早间" if "morning" in html_path else "晚间"
        try:
            send_via_smtp(sender, password, recipient, html, period)
            print("✅ 测试邮件发送成功！请检查收件箱")
        except Exception as e:
            print(f"❌ 发送失败: {e}")
            print("常见原因:")
            print("  1. 应用密码错误（请重新生成）")
            print("  2. Gmail 未开启 IMAP")
            print("  3. 使用了登录密码而非应用密码")

if __name__ == "__main__":
    main()
