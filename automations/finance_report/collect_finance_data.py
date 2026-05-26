# -*- coding: utf-8 -*-
"""
财经信息自动化 - 数据采集与报告生成
每日 8:00 / 20:00 发送邮件报告
"""

import akshare as ak
import pandas as pd
import json, os, sys, datetime, re
from datetime import datetime, timedelta, timezone

import requests

REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")
os.makedirs(REPORT_DIR, exist_ok=True)
CN_TZ = timezone(timedelta(hours=8))

def get_today_str(): return datetime.now(CN_TZ).strftime("%Y%m%d")
def get_now_str(): return datetime.now(CN_TZ).strftime("%Y-%m-%d %H:%M:%S")
def get_period_label():
    return "早间" if datetime.now(CN_TZ).hour < 12 else "晚间"

# ======== 涨停板数据采集 ========
def collect_limit_up_stocks():
    try:
        today = get_today_str()
        df = ak.stock_zt_pool_em(date=today)
        if df is not None and not df.empty:
            return df.to_dict("records")
    except Exception as e:
        return [{"error": str(e)}]
    return []

# ======== 一字板分析 ========
def analyze_yiziban_stocks(limit_stocks):
    if not limit_stocks or (isinstance(limit_stocks, list) and len(limit_stocks) > 0 and "error" in limit_stocks[0]):
        return []
    analyzed = []
    for s in limit_stocks[:15]:
        code = s.get("代码", s.get("code", ""))
        name = s.get("名称", s.get("name", ""))
        price = s.get("最新价", s.get("price", ""))
        pct = s.get("涨跌幅", s.get("pct", ""))
        industry = s.get("所属行业", s.get("industry", ""))
        bc = s.get("连板数", s.get("board_count", 1))
        ft = s.get("首次封板时间", s.get("first_limit_time", s.get("封板时间", "")))
        bt = s.get("炸板次数", s.get("break_times", 0))
        funds = s.get("封板资金", s.get("funds", 0))
        try: bc = int(bc) if bc else 1
        except: bc = 1
        try: bt = int(bt) if bt else 0
        except: bt = 0
        reasons = []
        if bc >= 4: reasons.append("高位连板龙头")
        elif bc >= 2: reasons.append("连板接力")
        if industry: reasons.append(f"所属[{industry}]板块")
        ft_s = str(ft)
        if ft_s and ft_s <= "0935" and ft_s >= "0900": reasons.append("早盘秒板,资金抢筹")
        elif ft_s and ft_s <= "1000": reasons.append("早盘快速封板")
        if bt == 0: reasons.append("封板坚决,无开板")
        elif bt <= 2: reasons.append(f"炸板{bt}次后回封")
        try:
            fv = float(funds) if funds else 0
            if fv > 100000000: reasons.append(f"封板资金{fv/100000000:.1f}亿")
        except: pass
        analyzed.append({
            "code": code, "name": name, "price": price,
            "pct": str(pct)[:6] if pct else "",
            "board_count": bc, "industry": industry,
            "reason": "".join(reasons) if reasons else "涨停封板"
        })
    return analyzed

# ======== 财联社新闻 ========
def collect_cailianshe_news():
    try:
        url = "https://www.cls.cn/api/telegraph"
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.cls.cn/telegraph"}
        r = requests.get(url, params={"category": "all", "limit": 50}, headers=headers, timeout=15)
        data = r.json()
        results = []
        for item in data.get("data", {}).get("roll_data", [])[:50]:
            content = item.get("content", "")
            title = item.get("title", "") or content[:80]
            if title:
                title = title.replace("<br>", " ").replace("<br/>", " ")
                results.append({"title": title[:150], "time": str(item.get("ctime", ""))[:19], "source": "财联社"})
        return results
    except Exception as e:
        return [{"error": str(e)}]

# ======== 新浪财经新闻 ========
def collect_sina_finance_news():
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get("https://feed.mix.sina.com.cn/api/roll/get",
            params={"pageid": "153", "lid": "2509", "num": 50}, headers=headers, timeout=15)
        data = r.json()
        results = []
        for item in data.get("result", {}).get("data", [])[:50]:
            title = item.get("title", "")
            if title:
                results.append({"title": title, "time": str(item.get("ctime", ""))[:19], "source": "新浪财经"})
        return results
    except Exception as e:
        return [{"error": str(e)}]

# ======== 金十数据新闻 ========
def collect_jin10_news():
    try:
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.jin10.com/"}
        r = requests.get("https://flash-api.jin10.com/get_flash_list",
            params={"channel": "-8200", "vip": "1"}, headers=headers, timeout=15)
        data = r.json()
        results = []
        for item in data.get("data", [])[:50]:
            content = item.get("data", {}).get("content", "") or item.get("title", "")
            if content:
                content = re.sub(r"<[^>]+>", "", content)
                results.append({"title": content[:150], "time": str(item.get("time", ""))[:19], "source": "金十数据"})
        return results
    except Exception as e:
        return [{"error": str(e)}]

# ======== 彭博社新闻 (RSS) ========
def collect_bloomberg_news():
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get("https://feeds.bloomberg.com/markets/news.rss", headers=headers, timeout=15)
        results = []
        from xml.etree import ElementTree
        root = ElementTree.fromstring(r.content)
        for entry in root.iter("{http://www.w3.org/2005/Atom}entry"):
            title = entry.findtext("{http://www.w3.org/2005/Atom}title", "")
            pub = entry.findtext("{http://www.w3.org/2005/Atom}published", "")
            if title:
                results.append({"title": title, "time": pub[:16], "source": "彭博社"})
            if len(results) >= 50: break
        if not results:
            for item in root.iter("item"):
                title = item.findtext("title", "")
                pub = item.findtext("pubDate", "")
                if title: results.append({"title": title, "time": pub[:16], "source": "彭博社"})
                if len(results) >= 50: break
        return results
    except Exception as e:
        return [{"error": str(e)}]

# ======== 市场概况 ========
def collect_market_overview():
    try:
        indices = ak.stock_zh_index_spot_sina()
        ki = ["上证指数", "深证成指", "创业板指", "科创50"]
        result = []
        for _, row in indices.iterrows():
            if row.get("名称") in ki:
                pct = str(row.get("涨跌幅", ""))
                if pct and not pct.startswith(("+", "-")):
                    try:
                        if float(pct) > 0: pct = "+" + pct
                    except: pass
                result.append({"name": row.get("名称", ""), "price": row.get("最新价", ""), "pct": pct})
        return result
    except Exception as e:
        return [{"error": str(e)}]

# ======== HTML报告生成 ========
def generate_html_report(limit_analysis, market_data, news_sources):
    now = get_now_str()
    period = get_period_label()
    lr = ""
    for i, s in enumerate(limit_analysis[:15], 1):
        bc = s.get("board_count", 1)
        color = "#e74c3c" if bc >= 4 else "#e67e22" if bc >= 2 else "#f39c12"
        lr += "<tr>"
        lr += f"<td>{i}</td>"
        lr += "<td>" + s.get("name", "") + "<br><small>" + s.get("code", "") + "</small></td>"
        lr += f"<td style=color:{color};font-weight:bold>{s.get('pct','')}</td>"
        lr += f"<td><span style=background:{color};color:#fff;padding:2px 8px;border-radius:10px;font-size:12px>{bc}" + "连板</span></td>"
        lr += f"<td>{s.get('industry','')}</td>"
        lr += f"<td>{s.get('reason','')}</td></tr>"
        lr += "</tr>"
    mr = ""
    for m in market_data:
        p = str(m.get("pct", ""))
        c = "#27ae60" if p.startswith("-") else "#e74c3c"
        mr += f"<tr><td>{m.get('name','')}</td><td>{m.get('price','')}</td><td style=color:{c};font-weight:bold>{p}</td></tr>"
    nb = ""
    em = {"财联社": "📰", "新浪财经": "🌐", "金十数据": "⚡", "彭博社": "🌍"}
    for sn, nl in news_sources.items():
        if not nl: continue
        if isinstance(nl[0], dict) and "error" in nl[0]:
            nb += f"<h3>{em.get(sn,"📰")} {sn}</h3><p>暂时无法获取</p>"
            continue
        items = ""
        for n in nl[:15]:
            t = n.get("title", "")[:150]
            if not t: continue
            tm = n.get("time", "")[:19]
            items += f"<li><span>{tm}</span>{t}</li>"
        if items:
            nb += f"<h3>{em.get(sn,"📰")} {sn}</h3><ol>{items}</ol>"
    html = "<html><head><meta charset=UTF-8><style>"
    html += "body{font-family:-apple-system,Microsoft YaHei,sans-serif;background:#f0f2f5;padding:20px}"
    html += ".container{max-width:820px;margin:0 auto;background:#fff;border-radius:16px;padding:35px}"
    html += ".header{border-bottom:3px solid #e74c3c;padding-bottom:18px;margin-bottom:28px}"
    html += ".header h1{color:#1a1a2e;font-size:26px}"
    html += ".sub{color:#95a5a6;font-size:13px}"
    html += ".st{background:linear-gradient(135deg,#1a1a2e,#16213e);color:#fff;padding:12px 20px;border-radius:8px;font-size:16px;margin:28px 0 18px}"
    html += "table{width:100%;border-collapse:collapse;margin:12px 0}"
    html += "th{background:#2c3e50;color:#fff;padding:12px 14px;text-align:left}"
    html += "td{padding:12px 14px;border-bottom:1px solid #f0f0f0}"
    html += "tr:hover{background:#f8f9fa}"
    html += ".ns{margin:16px 0;padding:18px 20px;background:#fafbfc;border-radius:10px;border-left:4px solid #3498db}"
    html += ".ns h3{margin:0 0 12px;color:#2c3e50}"
    html += ".ns li{margin:10px 0;line-height:1.6;color:#444}"
    html += ".nt{color:#95a5a6;font-size:12px;margin-right:10px;font-family:monospace}"
    html += ".ft{text-align:center;color:#b0b0b0;font-size:12px;margin-top:35px;padding-top:18px;border-top:1px solid #eee}"
    html += "</style></head><body><div class=container>"
    html += f"<div class=header><h1>📊 财经信息日报 — {period}报</h1><div class=sub>📅 {now} | 东方财富/雪球/财联社/新浪财经/金十数据/彭博社</div></div>"
    html += f"<div class=st>📈 市场概况</div><table><tr><th>指数</th><th>最新价</th><th>涨跌幅</th></tr>{mr}</table>"
    html += f"<div class=st>🔥 一字板人气股分析</div><p>连板数越高、封板越早的股票关注度越高</p>"
    html += f"<table><tr><th>#</th><th>名称</th><th>涨跌幅</th><th>连板</th><th>行业</th><th>原因分析</th></tr>{lr}</table>"
    html += nb
    html += "<div class=ft>🔄 Codex 自动化 · 智慧乡村 | 每日 08:00/20:00 发送 | 仅供参考</div>"
    html += "</div></body></html>"
    return html

# ======== 主函数 ========
def main():
    print(f"[{get_now_str()}] 开始采集财经数据...")
    print("[1/5] 市场指数..."); market_data = collect_market_overview()
    print("[2/5] 涨停板数据..."); limit_stocks = collect_limit_up_stocks()
    print("[3/5] 一字板分析..."); limit_analysis = analyze_yiziban_stocks(limit_stocks)
    print("[4/5] 24h要闻采集...")
    news_sources = {
        "财联社": collect_cailianshe_news(),
        "新浪财经": collect_sina_finance_news(),
        "金十数据": collect_jin10_news(),
        "彭博社": collect_bloomberg_news(),
    }
    print("[5/5] 生成报告...")
    html = generate_html_report(limit_analysis, market_data, news_sources)
    tag = "morning" if get_period_label() == "早间" else "evening"
    fname = f"finance_report_{get_today_str()}_{tag}.html"
    fpath = os.path.join(REPORT_DIR, fname)
    with open(fpath, "w", encoding="utf-8") as f: f.write(html)
    print(f"[OK] 报告已生成: {fpath}")
    print(f"REPORT_PATH:{fpath}")
    return fpath, html

if __name__ == "__main__":
    main()
