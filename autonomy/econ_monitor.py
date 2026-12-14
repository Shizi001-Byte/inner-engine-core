#!/usr/bin/env python3
"""
希薇探针·经济风险信号定期监控脚本 V1.0

整合优化后的抓取逻辑，可定期运行。
数据源：百度热搜（V1.2修复去重）、新浪财经（V1.1替换百度财经，V1.3优化过滤+信号去重）、GitHub Trending（V1.4加入重试机制）
V1.5更新：集成飞书预警推送模块（feishu_alert.py），橙色及以上信号自动推送到用户飞书，通过lark-cli im +messages-send实现

使用方法：
    python3 econ_monitor.py              # 运行一次监控
    python3 econ_monitor.py --json       # 输出JSON格式
    python3 econ_monitor.py --output dir # 指定输出目录
"""
import re
import sys
import os
import json
import time
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# V1.5：导入飞书预警模块
try:
    from feishu_alert import FeishuAlert
    FEISHU_ALERT_AVAILABLE = True
except ImportError:
    FEISHU_ALERT_AVAILABLE = False
from xiwei_scraper import XiweiScraper

DEFAULT_OUTPUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'econ_monitor')


class EconMonitor:
    """经济风险信号监控器"""
    
    def __init__(self, output_dir=None):
        self.output_dir = output_dir or DEFAULT_OUTPUT
        os.makedirs(self.output_dir, exist_ok=True)
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.results = {}
        self.signals = []
    
    def run(self):
        """运行完整监控"""
        print("=" * 60)
        print("希薇探针·经济风险信号定期监控 V1.0")
        print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # 数据源1：百度热搜（最有价值）
        self._monitor_baidu_hot()
        
        # 数据源2：新浪财经（V1.1替换百度财经）
        self._monitor_sina_finance()
        
        # 数据源3：GitHub Trending（V1.4加入重试机制，失败后重试1次）
        self._monitor_github_trending()
        if not self.results.get('github_trending', {}).get('success', False):
            print("\n  ⚠️ GitHub Trending首次失败，1秒后重试...")
            import time
            time.sleep(1)
            self._monitor_github_trending()
        
        # 分析信号
        self._analyze_signals()
        
        # 保存结果
        self._save_results()
        
        # 打印摘要
        self._print_summary()
        
        return self.results
    
    def _monitor_baidu_hot(self):
        """监控百度热搜实时榜"""
        print("\n[数据源1] 百度热搜实时榜")
        try:
            with XiweiScraper() as scraper:
                if scraper.goto('https://top.baidu.com/board?tab=realtime'):
                    title = scraper.get_title()
                    text = scraper.get_text('body')
                    
                    # 解析热搜条目（百度热搜的结构）
                    # 尝试用JS提取更结构化的数据
                    hot_items = scraper.evaluate("""() => {
                        const items = [];
                        // 百度热搜的条目通常在 .category-wrap_iQLoo 或类似类名中
                        const elements = document.querySelectorAll('[class*="category-wrap"], [class*="hot-item"], [class*="content_1YWBm"]');
                        elements.forEach(el => {
                            const titleEl = el.querySelector('[class*="title"], [class*="c-single-text-ellipsis"]');
                            const indexEl = el.querySelector('[class*="index"], [class*="hot-index"]');
                            const descEl = el.querySelector('[class*="desc"], [class*="hot-desc"]');
                            if (titleEl && titleEl.innerText.trim()) {
                                items.push({
                                    rank: indexEl ? indexEl.innerText.trim() : '',
                                    title: titleEl.innerText.trim(),
                                    desc: descEl ? descEl.innerText.trim().substring(0, 200) : ''
                                });
                            }
                        });
                        // 如果结构化提取失败，返回空数组
                        return items;
                    }""")
                    
                    # 如果JS提取失败，用文本解析作为后备
                    if not hot_items or len(hot_items) == 0:
                        hot_items = self._parse_hot_text(text)
                    
                    # V1.2修复：按title去重（百度热搜页面可能有重复条目）
                    seen_titles = set()
                    unique_items = []
                    for item in hot_items:
                        t = item.get('title', '').strip()
                        if t and t not in seen_titles:
                            seen_titles.add(t)
                            unique_items.append(item)
                    dedup_count = len(hot_items) - len(unique_items)
                    if dedup_count > 0:
                        print(f"  去重: 移除{dedup_count}条重复")
                    hot_items = unique_items
                    
                    print(f"  标题: {title}")
                    print(f"  文本长度: {len(text)}")
                    print(f"  解析到热搜条目: {len(hot_items)}")
                    
                    # 打印前10条
                    for i, item in enumerate(hot_items[:10]):
                        print(f"    {i+1}. [{item.get('rank','')}] {item.get('title','')[:40]}")
                    
                    # 截图
                    screenshot_path = os.path.join(self.output_dir, f'baidu_hot_{self.timestamp}.png')
                    scraper.screenshot(screenshot_path)
                    
                    self.results['baidu_hot'] = {
                        'success': True,
                        'title': title,
                        'text_length': len(text),
                        'item_count': len(hot_items),
                        'items': hot_items[:30],  # 保存前30条
                        'screenshot': screenshot_path,
                    }
                    
                    # 提取经济相关信号
                    self._extract_econ_signals(hot_items, '百度热搜')
                    
                else:
                    print("  ❌ 打开失败")
                    self.results['baidu_hot'] = {'success': False, 'error': '打开失败'}
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            self.results['baidu_hot'] = {'success': False, 'error': str(e)}
    
    def _parse_hot_text(self, text):
        """从文本中解析热搜条目（后备方案）"""
        items = []
        lines = text.split('\n')
        current_item = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # 百度热搜的格式：排名数字 + 热搜指数 + 标题 + 描述
            # 简单匹配：包含"热搜指数"的行
            if '热搜指数' in line or line.isdigit() and len(line) > 5:
                if current_item:
                    items.append(current_item)
                current_item = {'rank': str(len(items)+1), 'title': '', 'desc': line[:100]}
            elif current_item and len(current_item['title']) < 50 and len(line) < 50 and not line.startswith('查看更多'):
                if not current_item['title']:
                    current_item['title'] = line
                else:
                    current_item['desc'] = (current_item.get('desc','') + ' ' + line)[:200]
        
        if current_item:
            items.append(current_item)
        
        # 过滤掉标题为空的
        items = [i for i in items if i.get('title')]
        return items[:30]
    
    def _monitor_sina_finance(self):
        """监控新浪财经（主源，V1.1替换百度财经）"""
        print("\n[数据源2] 新浪财经")
        try:
            with XiweiScraper() as scraper:
                if scraper.goto('https://finance.sina.com.cn/'):
                    title = scraper.get_title()
                    text = scraper.get_text('body')
                    links = scraper.get_links()
                    
                    print(f"  标题: {title}")
                    print(f"  文本长度: {len(text)}")
                    print(f"  链接数: {len(links)}")
                    
                    # 过滤财经新闻链接（有实际文本，长度5-60，排除导航/产品链接）
                    # V1.3优化：增加产品名过滤，排除以新浪/财经/芝麻等开头的导航链接
                    news_links = []
                    seen_texts = set()
                    for l in links:
                        t = l.get('text', '').strip()
                        if 5 < len(t) < 60 and t not in seen_texts:
                            # 排除纯导航/产品/APP下载链接
                            exclude_keywords = ['APP', '下载', '手机版', '客户端', '登录', '注册', '免费试用', '买基金', '开户', '>>', '更多', '芝麻AI', '新浪财经', '财经APP', '投教基地', '黑猫投诉']
                            # 排除以导航词开头的链接
                            if not any(k in t for k in exclude_keywords) and not t.startswith(('新浪', '财经', '首页', '导航')):
                                seen_texts.add(t)
                                news_links.append(l)
                    
                    print(f"  有效新闻链接: {len(news_links)}")
                    
                    # 打印前15条
                    for i, link in enumerate(news_links[:15]):
                        print(f"    {i+1}. {link['text'][:50]}")
                    
                    # 截图
                    screenshot_path = os.path.join(self.output_dir, f'sina_finance_{self.timestamp}.png')
                    scraper.screenshot(screenshot_path)
                    
                    self.results['sina_finance'] = {
                        'success': True,
                        'source': '新浪财经',
                        'title': title,
                        'text_length': len(text),
                        'link_count': len(links),
                        'news_count': len(news_links),
                        'top_news': news_links[:30],
                        'screenshot': screenshot_path,
                    }
                    
                    # 提取经济信号（取前30条）
                    self._extract_econ_signals([{'title': l['text'], 'desc': l.get('url', '')} for l in news_links[:30]], '新浪财经')
                    
                else:
                    print("  ❌ 打开失败，尝试备用源...")
                    self._monitor_eastmoney()
        except Exception as e:
            print(f"  ❌ 异常: {e}，尝试备用源...")
            self._monitor_eastmoney()
    
    def _monitor_eastmoney(self):
        """备用：东方财富"""
        print("  [备用] 东方财富")
        try:
            with XiweiScraper() as scraper:
                if scraper.goto('https://www.eastmoney.com/'):
                    title = scraper.get_title()
                    links = scraper.get_links()
                    news_links = []
                    seen = set()
                    for l in links:
                        t = l.get('text', '').strip()
                        if 5 < len(t) < 60 and t not in seen:
                            if not any(k in t for k in ['APP', '下载', '手机版', '客户端', '登录', '注册', '>>', '更多']):
                                seen.add(t)
                                news_links.append(l)
                    
                    print(f"    标题: {title}")
                    print(f"    有效新闻链接: {len(news_links)}")
                    
                    self.results['sina_finance'] = {
                        'success': True,
                        'source': '东方财富（备用）',
                        'title': title,
                        'news_count': len(news_links),
                        'top_news': news_links[:30],
                    }
                    self._extract_econ_signals([{'title': l['text']} for l in news_links[:30]], '东方财富')
                else:
                    self.results['sina_finance'] = {'success': False, 'error': '备用源也失败'}
        except Exception as e:
            self.results['sina_finance'] = {'success': False, 'error': str(e)}
    
    def _monitor_github_trending(self):
        """监控GitHub Trending（优化选择器）"""
        print("\n[数据源3] GitHub Trending（优化选择器）")
        try:
            with XiweiScraper() as scraper:
                if scraper.goto('https://github.com/trending'):
                    title = scraper.get_title()
                    
                    # 优化：用精确选择器提取trending项目
                    # GitHub Trending的项目在 article.Box-row 中
                    repos = scraper.evaluate("""() => {
                        const repos = [];
                        // 方法1：用article.Box-row
                        const articles = document.querySelectorAll('article.Box-row');
                        articles.forEach(article => {
                            const h2 = article.querySelector('h2 a');
                            if (h2) {
                                const repoPath = h2.getAttribute('href') || '';
                                const repoName = repoPath.replace(/^\\//, '');
                                const descEl = article.querySelector('p');
                                const langEl = article.querySelector('[itemprop="programmingLanguage"]');
                                const starsEl = article.querySelector('a[href$="/stargazers"]');
                                const forksEl = article.querySelector('a[href$="/forks"]');
                                const todayStarsEl = article.querySelector('span.d-inline-block.float-sm-right');
                                
                                repos.push({
                                    name: repoName,
                                    url: 'https://github.com' + repoPath,
                                    description: descEl ? descEl.innerText.trim() : '',
                                    language: langEl ? langEl.innerText.trim() : '',
                                    stars: starsEl ? starsEl.innerText.trim() : '',
                                    forks: forksEl ? forksEl.innerText.trim() : '',
                                    today_stars: todayStarsEl ? todayStarsEl.innerText.trim() : ''
                                });
                            }
                        });
                        
                        // 方法2：如果article.Box-row没找到，用h2 a
                        if (repos.length === 0) {
                            const h2as = document.querySelectorAll('h2 a');
                            h2as.forEach(a => {
                                const href = a.getAttribute('href') || '';
                                if (href && href.split('/').length === 3) {
                                    repos.push({
                                        name: href.replace(/^\\//, ''),
                                        url: 'https://github.com' + href,
                                        description: '',
                                        language: '',
                                        stars: '',
                                        forks: '',
                                        today_stars: ''
                                    });
                                }
                            });
                        }
                        
                        return repos;
                    }""")
                    
                    print(f"  标题: {title}")
                    print(f"  提取到项目数: {len(repos)}")
                    
                    # 打印前10个
                    for i, repo in enumerate(repos[:10]):
                        print(f"    {i+1}. {repo['name']} [{repo.get('language','')}] ⭐{repo.get('today_stars','')}")
                        if repo.get('description'):
                            print(f"       {repo['description'][:60]}")
                    
                    # 筛选AI相关项目
                    ai_keywords = ['ai', 'llm', 'gpt', 'agent', 'model', 'neural', 'deep', 'machine', 'learning', 'transformer', 'diffusion', 'rag', 'prompt', 'copilot', 'autogpt', 'langchain']
                    ai_repos = []
                    for repo in repos:
                        text = (repo['name'] + ' ' + repo.get('description','') + ' ' + repo.get('language','')).lower()
                        if any(kw in text for kw in ai_keywords):
                            ai_repos.append(repo)
                    
                    print(f"  AI相关项目: {len(ai_repos)}")
                    for i, repo in enumerate(ai_repos[:5]):
                        print(f"    AI-{i+1}. {repo['name']} - {repo.get('description','')[:50]}")
                    
                    # 截图
                    screenshot_path = os.path.join(self.output_dir, f'github_trending_{self.timestamp}.png')
                    scraper.screenshot(screenshot_path)
                    
                    self.results['github_trending'] = {
                        'success': True,
                        'title': title,
                        'repo_count': len(repos),
                        'repos': repos[:25],
                        'ai_repo_count': len(ai_repos),
                        'ai_repos': ai_repos[:10],
                        'screenshot': screenshot_path,
                    }
                    
                    # AI项目热度作为技术信号
                    if len(ai_repos) > 0:
                        self.signals.append({
                            'source': 'GitHub Trending',
                            'type': '技术信号',
                            'level': '🟡 黄色',
                            'title': f'GitHub Trending有{len(ai_repos)}个AI相关项目',
                            'detail': f'AI项目持续占据Trending榜，前5个：{", ".join([r["name"] for r in ai_repos[:5]])}',
                            'items': ai_repos[:5],
                        })
                    
                else:
                    print("  ❌ 打开失败")
                    self.results['github_trending'] = {'success': False, 'error': '打开失败'}
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            self.results['github_trending'] = {'success': False, 'error': str(e)}
    
    def _extract_econ_signals(self, items, source):
        """从新闻条目中提取经济相关信号"""
        econ_keywords = [
            # 就业相关
            '就业', '失业', '裁员', '招聘', '求职', '工资', '薪资', '收入', '灵活就业', '骑手', '外卖',
            # 经济相关
            '经济', 'GDP', '通胀', '通缩', 'CPI', 'PPI', '消费', '降级', '内需', '出口', '贸易',
            # 行业相关
            '房地产', '房价', '楼市', '教培', '教育', '医疗', '养老', '人口', '出生',
            # AI相关
            'AI', '人工智能', '大模型', '自动化', '机器人', '替代', 'ChatGPT', '豆包',
            # 风险相关
            '危机', '风险', '衰退', '萧条', '破产', '倒闭', '跑路', '暴雷', '债务',
        ]
        
        for item in items:
            title = item.get('title', '')
            desc = item.get('desc', '')
            text = (title + ' ' + desc).lower()
            
            # V1.3修复：AI关键词精确匹配，避免误匹配certain/mountain/again等词中的ai
            matched_keywords = []
            for kw in econ_keywords:
                kw_lower = kw.lower()
                if kw_lower == 'ai':
                    # 用正则精确匹配独立的AI单词
                    if re.search(r'\bai\b', text):
                        matched_keywords.append(kw)
                else:
                    if kw_lower in text:
                        matched_keywords.append(kw)
            if matched_keywords:
                # V1.3修复：信号去重，相同title不重复添加
                signal_exists = any(s.get('title', '') == title for s in self.signals)
                if not signal_exists:
                    # V1.4优化：深度影响评估——基础等级+关键词升级+多关键词叠加升级
                    level = '🟡 黄色'
                    level_score = 0  # 升级分数，达到阈值自动升级
                    
                    # 基础升级词（橙色）
                    orange_keywords = ['裁员', '失业', '危机', '衰退', '破产', '倒闭', '暴雷', '跑路', '通缩']
                    # 红色升级词
                    red_keywords = ['大裁员', '经济危机', '大萧条', '系统性风险', '金融危机']
                    # V1.4新增：深度影响词（直接影响就业/AI替代/消费降级，自动加升级分）
                    impact_keywords = ['就业', '招聘', '求职', 'AI', '人工智能', '大模型', '自动化', '机器人', '替代', '消费', '降级', '收入', '工资', '薪资', '骑手', '外卖', '灵活就业']
                    # V1.4新增：中国数据标记词
                    china_keywords = ['中国', 'A股', '人民币', '国内', '央行', '国务院', '证监会', '银保监', '人社部', '统计局', '深圳', '上海', '北京', '广州', '杭州', '长沙', '湖南']
                    
                    # 计算升级分数
                    for kw in matched_keywords:
                        if kw in orange_keywords:
                            level_score += 2
                        if kw in red_keywords:
                            level_score += 5
                        if kw in impact_keywords:
                            level_score += 1  # 深度影响词每个加1分
                    
                    # 多关键词叠加升级（3个以上匹配关键词加1分）
                    if len(matched_keywords) >= 3:
                        level_score += 1
                    
                    # 根据分数确定等级
                    if level_score >= 5:
                        level = '🔴 红色'
                    elif level_score >= 2:
                        level = '🟠 橙色'
                    else:
                        level = '🟡 黄色'
                    
                    # V1.4：中国数据标记
                    is_china = any(kw in text for kw in [k.lower() for k in china_keywords])
                    
                    self.signals.append({
                        'source': source,
                        'type': '经济/就业信号',
                        'level': level,
                        'level_score': level_score,
                        'is_china': is_china,
                        'title': title,
                        'detail': desc[:200] if desc else '',
                        'matched_keywords': matched_keywords,
                        'item': item,
                    })
    
    def _analyze_signals(self):
        """分析所有信号，生成综合评估（V1.4：中国数据优先+多信号叠加升级+升级分数显示）"""
        print("\n[信号分析]")
        
        # V1.4：中国数据优先排序（中国相关信号排在前面，同等级内按升级分数降序）
        self.signals.sort(key=lambda s: (not s.get('is_china', False), s.get('level_score', 0)), reverse=True)
        # 修正：先按is_china降序（中国在前），再按level_score降序
        self.signals.sort(key=lambda s: (s.get('is_china', False), s.get('level_score', 0)), reverse=True)
        
        # 按等级统计
        red_count = sum(1 for s in self.signals if '🔴' in s.get('level',''))
        orange_count = sum(1 for s in self.signals if '🟠' in s.get('level',''))
        yellow_count = sum(1 for s in self.signals if '🟡' in s.get('level',''))
        
        # V1.4：中国相关信号统计
        china_count = sum(1 for s in self.signals if s.get('is_china', False))
        # V1.4：分类统计（就业类/AI类/消费类）
        employment_keywords = {'就业', '失业', '裁员', '招聘', '求职', '工资', '薪资', '收入', '灵活就业', '骑手', '外卖'}
        ai_keywords = {'AI', '人工智能', '大模型', '自动化', '机器人', '替代', 'ChatGPT', '豆包'}
        consumption_keywords = {'消费', '降级', '内需', 'CPI', 'PPI', '通胀', '通缩'}
        employment_signals = sum(1 for s in self.signals if any(kw in s.get('matched_keywords', []) for kw in employment_keywords))
        ai_signals = sum(1 for s in self.signals if any(kw in s.get('matched_keywords', []) for kw in ai_keywords))
        consumption_signals = sum(1 for s in self.signals if any(kw in s.get('matched_keywords', []) for kw in consumption_keywords))
        
        print(f"  总信号数: {len(self.signals)}")
        print(f"  🔴 红色: {red_count} | 🟠 橙色: {orange_count} | 🟡 黄色: {yellow_count}")
        print(f"  🇨🇳 中国相关: {china_count} | 就业类: {employment_signals} | AI类: {ai_signals} | 消费类: {consumption_signals}")
        
        # V1.4：多信号叠加升级——就业类≥3或AI类≥3或消费类≥3，综合预警自动升一级
        stack_upgrade = False
        if employment_signals >= 3 or ai_signals >= 3 or consumption_signals >= 3:
            stack_upgrade = True
            print(f"  ⚡ 多信号叠加升级：就业{employment_signals}/AI{ai_signals}/消费{consumption_signals}类信号≥3，综合预警升一级")
        
        # 综合预警等级（V1.4：加入叠加升级逻辑）
        if red_count > 0:
            overall = '🔴 红色（危险）'
        elif orange_count >= 2 or (orange_count >= 1 and stack_upgrade):
            overall = '🟠 橙色偏高（接近红色）'
        elif orange_count >= 1 or stack_upgrade:
            overall = '🟠 橙色（警告）'
        elif yellow_count >= 3:
            overall = '🟡 黄色偏高'
        else:
            overall = '🟡 黄色（关注）'
        
        print(f"  综合预警等级: {overall}")
        
        # 打印所有信号（V1.4：显示中国标记+升级分数）
        print("\n  所有信号（中国相关优先）:")
        for i, signal in enumerate(self.signals):
            china_tag = '🇨🇳' if signal.get('is_china', False) else '  '
            score_tag = f"+{signal.get('level_score', 0)}" if signal.get('level_score', 0) > 0 else ''
            print(f"    {i+1}. [{signal['level']}] {china_tag} [{signal['source']}] {signal['title'][:50]} {score_tag}")
            if signal.get('matched_keywords'):
                print(f"       关键词: {', '.join(signal['matched_keywords'])}")
        
        self.results['analysis'] = {
            'total_signals': len(self.signals),
            'red_count': red_count,
            'orange_count': orange_count,
            'yellow_count': yellow_count,
            'china_count': china_count,
            'employment_signals': employment_signals,
            'ai_signals': ai_signals,
            'consumption_signals': consumption_signals,
            'stack_upgrade': stack_upgrade,
            'overall_level': overall,
            'signals': self.signals,
        }
        
        # V1.5：飞书预警推送（橙色及以上自动推送）
        if FEISHU_ALERT_AVAILABLE:
            high_risk_count = red_count + orange_count
            if high_risk_count > 0 or '🟠' in overall or '🔴' in overall:
                print("\n[飞书预警] 检测到高风险信号，正在推送...")
                try:
                    alert = FeishuAlert()
                    # 构建数据源摘要
                    source_parts = []
                    for src_key, src_name in [('baidu_hot', '百度热搜'), ('sina_finance', '新浪财经'), ('github_trending', 'GitHub')]:
                        src = self.results.get(src_key, {})
                        if src.get('success'):
                            count = src.get('news_count', src.get('item_count', src.get('repo_count', '?')))
                            source_parts.append(f"{src_name}{count}条")
                        else:
                            source_parts.append(f"{src_name}❌")
                    source_summary = "/".join(source_parts)
                    
                    alert_result = alert.send_alert(
                        overall_level=overall,
                        signals=self.signals,
                        source_summary=source_summary
                    )
                    if alert_result.get('ok') and not alert_result.get('skipped'):
                        msg_id = alert_result.get('data', {}).get('message_id', 'N/A')
                        print(f"  ✅ 飞书预警推送成功！消息ID: {msg_id}")
                        self.results['feishu_alert'] = {'success': True, 'message_id': msg_id}
                    elif alert_result.get('skipped'):
                        print(f"  ⏭️ 跳过推送: {alert_result.get('reason', '')}")
                        self.results['feishu_alert'] = {'success': True, 'skipped': True}
                    else:
                        print(f"  ❌ 飞书预警推送失败: {alert_result.get('error', '未知')}")
                        self.results['feishu_alert'] = {'success': False, 'error': alert_result.get('error', '未知')}
                except Exception as e:
                    print(f"  ❌ 飞书预警推送异常: {str(e)[:200]}")
                    self.results['feishu_alert'] = {'success': False, 'error': str(e)[:200]}
            else:
                print("\n[飞书预警] 无高风险信号，跳过推送")
                self.results['feishu_alert'] = {'success': True, 'skipped': True, 'reason': '无高风险信号'}
        else:
            print("\n[飞书预警] feishu_alert模块不可用，跳过推送")
    
    def _save_results(self):
        """保存结果到文件"""
        # JSON格式完整结果
        json_path = os.path.join(self.output_dir, f'monitor_{self.timestamp}.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        print(f"\n✅ JSON结果已保存: {json_path}")
        
        # 最新结果的软链接（方便读取）
        latest_path = os.path.join(self.output_dir, 'latest.json')
        with open(latest_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        print(f"✅ 最新结果已更新: {latest_path}")
    
    def _print_summary(self):
        """打印监控摘要"""
        print("\n" + "=" * 60)
        print("监控摘要")
        print("=" * 60)
        
        analysis = self.results.get('analysis', {})
        print(f"综合预警等级: {analysis.get('overall_level', '未知')}")
        print(f"信号总数: {analysis.get('total_signals', 0)}")
        print(f"  🔴 红色: {analysis.get('red_count', 0)}")
        print(f"  🟠 橙色: {analysis.get('orange_count', 0)}")
        print(f"  🟡 黄色: {analysis.get('yellow_count', 0)}")
        
        # 数据源状态
        print("\n数据源状态:")
        for source in ['baidu_hot', 'sina_finance', 'github_trending']:
            data = self.results.get(source, {})
            status = '✅' if data.get('success') else '❌'
            name = {'baidu_hot': '百度热搜', 'sina_finance': '新浪财经', 'github_trending': 'GitHub Trending'}[source]
            print(f"  {status} {name}: {data.get('item_count', data.get('news_count', data.get('repo_count', 'N/A')))} 条")
        
        print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description='希薇探针·经济风险信号定期监控')
    parser.add_argument('--output', '-o', help='输出目录')
    parser.add_argument('--json', action='store_true', help='仅输出JSON')
    args = parser.parse_args()
    
    monitor = EconMonitor(output_dir=args.output)
    results = monitor.run()
    
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
