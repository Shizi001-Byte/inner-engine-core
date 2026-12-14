#!/usr/bin/env python3
"""
希薇探针·Playwright通用网页抓取模块 V1.0

封装浏览器启动、网页打开、内容抓取、截图、浏览器关闭的完整流程。
自动处理版本不匹配的坑（指定executable_path）。

使用方法：
    from xiwei_scraper import XiweiScraper
    
    with XiweiScraper() as scraper:
        # 打开网页
        scraper.goto('https://github.com')
        
        # 获取页面标题
        title = scraper.get_title()
        
        # 获取页面文本
        text = scraper.get_text()
        
        # 获取特定元素文本
        element_text = scraper.get_element_text('h1')
        
        # 获取所有链接
        links = scraper.get_links()
        
        # 截图
        scraper.screenshot('/path/to/screenshot.png')
        
        # 获取HTML
        html = scraper.get_html()
        
        # 执行JS
        result = scraper.evaluate('() => document.title')
"""

import os
import time
import json
from typing import Optional, List, Dict, Any

# 设置Playwright浏览器路径（处理版本不匹配的坑）
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', '/opt/vm/preinstall/ms-playwright')

# 预装浏览器路径（版本不匹配，必须手动指定）
PREINSTALLED_CHROMIUM = '/opt/vm/preinstall/ms-playwright/chromium-1169/chrome-linux/chrome'

# 默认启动参数
DEFAULT_ARGS = [
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu',
    '--lang=zh-CN',
    '--disable-blink-features=AutomationControlled',  # 减少自动化检测
]

# 默认视口
DEFAULT_VIEWPORT = {'width': 1280, 'height': 720}

# 默认超时（毫秒）
DEFAULT_TIMEOUT = 30000


class XiweiScraper:
    """希薇探针·Playwright通用网页抓取器"""
    
    def __init__(
        self,
        headless: bool = True,
        viewport: Optional[Dict] = None,
        user_agent: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT,
        executable_path: Optional[str] = None,
        extra_args: Optional[List[str]] = None,
    ):
        """
        初始化抓取器
        
        Args:
            headless: 是否无头模式（默认True）
            viewport: 视口大小（默认1280x720）
            user_agent: 自定义User-Agent（默认使用浏览器默认）
            timeout: 默认超时时间（毫秒）
            executable_path: 浏览器可执行文件路径（默认使用预装1169版本）
            extra_args: 额外启动参数
        """
        self.headless = headless
        self.viewport = viewport or DEFAULT_VIEWPORT
        self.user_agent = user_agent
        self.timeout = timeout
        self.executable_path = executable_path or PREINSTALLED_CHROMIUM
        self.extra_args = extra_args or []
        
        self._playwright = None
        self._browser = None
        self._page = None
        self._last_url = None
        self._last_title = None
    
    def __enter__(self):
        """上下文管理器入口：启动浏览器"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口：关闭浏览器"""
        self.close()
        return False  # 不抑制异常
    
    def start(self):
        """启动浏览器和页面"""
        from playwright.sync_api import sync_playwright
        
        self._playwright = sync_playwright().start()
        
        args = DEFAULT_ARGS + self.extra_args
        
        self._browser = self._playwright.chromium.launch(
            headless=self.headless,
            executable_path=self.executable_path,
            args=args,
        )
        
        context_kwargs = {
            'viewport': self.viewport,
            'locale': 'zh-CN',
            'timezone_id': 'Asia/Shanghai',  # 设置为上海时区（覆盖系统的Singapore）
        }
        if self.user_agent:
            context_kwargs['user_agent'] = self.user_agent
        
        context = self._browser.new_context(**context_kwargs)
        context.set_default_timeout(self.timeout)
        
        self._page = context.new_page()
    
    def close(self):
        """关闭浏览器和Playwright"""
        if self._page:
            try:
                self._page.close()
            except Exception:
                pass
            self._page = None
        if self._browser:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
    
    def goto(self, url: str, wait_until: str = 'domcontentloaded', timeout: Optional[int] = None) -> bool:
        """
        打开网页
        
        Args:
            url: 目标URL
            wait_until: 等待条件（load/domcontentloaded/networkidle/commit）
            timeout: 超时时间（毫秒），None使用默认
        
        Returns:
            bool: 是否成功打开
        """
        try:
            self._page.goto(url, wait_until=wait_until, timeout=timeout or self.timeout)
            self._last_url = self._page.url
            self._last_title = self._page.title()
            return True
        except Exception as e:
            print(f"[XiweiScraper] 打开网页失败 {url}: {e}")
            return False
    
    def get_title(self) -> str:
        """获取页面标题"""
        try:
            return self._page.title()
        except Exception as e:
            print(f"[XiweiScraper] 获取标题失败: {e}")
            return ''
    
    def get_url(self) -> str:
        """获取当前URL"""
        try:
            return self._page.url
        except Exception:
            return self._last_url or ''
    
    def get_html(self) -> str:
        """获取页面完整HTML"""
        try:
            return self._page.content()
        except Exception as e:
            print(f"[XiweiScraper] 获取HTML失败: {e}")
            return ''
    
    def get_text(self, selector: str = 'body') -> str:
        """
        获取页面文本内容
        
        Args:
            selector: CSS选择器（默认body）
        
        Returns:
            str: 文本内容
        """
        try:
            return self._page.inner_text(selector)
        except Exception as e:
            print(f"[XiweiScraper] 获取文本失败 ({selector}): {e}")
            return ''
    
    def get_element_text(self, selector: str) -> str:
        """获取特定元素的文本（同get_text）"""
        return self.get_text(selector)
    
    def get_all_texts(self, selector: str) -> List[str]:
        """
        获取所有匹配元素的文本列表
        
        Args:
            selector: CSS选择器
        
        Returns:
            List[str]: 文本列表
        """
        try:
            elements = self._page.query_selector_all(selector)
            return [el.inner_text() for el in elements if el.inner_text().strip()]
        except Exception as e:
            print(f"[XiweiScraper] 获取所有文本失败 ({selector}): {e}")
            return []
    
    def get_links(self, include_url: bool = True) -> List[Dict[str, str]]:
        """
        获取页面所有链接
        
        Args:
            include_url: 是否包含URL
        
        Returns:
            List[Dict]: 链接列表，每项含text和url
        """
        try:
            links = self._page.evaluate("""() => {
                return Array.from(document.querySelectorAll('a')).map(a => ({
                    text: a.innerText?.trim() || '',
                    url: a.href || ''
                })).filter(l => l.url);
            }""")
            return links
        except Exception as e:
            print(f"[XiweiScraper] 获取链接失败: {e}")
            return []
    
    def get_images(self) -> List[Dict[str, str]]:
        """
        获取页面所有图片
        
        Returns:
            List[Dict]: 图片列表，每项含src和alt
        """
        try:
            images = self._page.evaluate("""() => {
                return Array.from(document.querySelectorAll('img')).map(img => ({
                    src: img.src || '',
                    alt: img.alt || ''
                })).filter(i => i.src);
            }""")
            return images
        except Exception as e:
            print(f"[XiweiScraper] 获取图片失败: {e}")
            return []
    
    def screenshot(self, path: str, full_page: bool = False) -> bool:
        """
        截图
        
        Args:
            path: 保存路径
            full_page: 是否全页面截图
        
        Returns:
            bool: 是否成功
        """
        try:
            self._page.screenshot(path=path, full_page=full_page)
            return True
        except Exception as e:
            print(f"[XiweiScraper] 截图失败: {e}")
            return False
    
    def evaluate(self, expression: str) -> Any:
        """
        执行JavaScript
        
        Args:
            expression: JS表达式或函数
        
        Returns:
            Any: 执行结果
        """
        try:
            return self._page.evaluate(expression)
        except Exception as e:
            print(f"[XiweiScraper] JS执行失败: {e}")
            return None
    
    def wait_for_selector(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        等待元素出现
        
        Args:
            selector: CSS选择器
            timeout: 超时时间
        
        Returns:
            bool: 是否出现
        """
        try:
            self._page.wait_for_selector(selector, timeout=timeout or self.timeout)
            return True
        except Exception:
            return False
    
    def fill(self, selector: str, value: str) -> bool:
        """填写表单"""
        try:
            self._page.fill(selector, value)
            return True
        except Exception as e:
            print(f"[XiweiScraper] 填写失败 ({selector}): {e}")
            return False
    
    def click(self, selector: str) -> bool:
        """点击元素"""
        try:
            self._page.click(selector)
            return True
        except Exception as e:
            print(f"[XiweiScraper] 点击失败 ({selector}): {e}")
            return False
    
    def get_page_info(self) -> Dict[str, Any]:
        """
        获取页面基本信息
        
        Returns:
            Dict: 含title、url、html_length、text_length、link_count、image_count
        """
        try:
            html = self.get_html()
            text = self.get_text()
            links = self.get_links()
            images = self.get_images()
            return {
                'title': self.get_title(),
                'url': self.get_url(),
                'html_length': len(html),
                'text_length': len(text),
                'link_count': len(links),
                'image_count': len(images),
            }
        except Exception as e:
            print(f"[XiweiScraper] 获取页面信息失败: {e}")
            return {}
    
    def scrape(
        self,
        url: str,
        selectors: Optional[Dict[str, str]] = None,
        screenshot_path: Optional[str] = None,
        wait_until: str = 'domcontentloaded',
    ) -> Dict[str, Any]:
        """
        一站式抓取：打开网页+抓取内容+截图
        
        Args:
            url: 目标URL
            selectors: 要抓取的选择器字典 {名称: CSS选择器}
            screenshot_path: 截图保存路径（None不截图）
            wait_until: 等待条件
        
        Returns:
            Dict: 抓取结果
        """
        result = {
            'url': url,
            'success': False,
            'title': '',
            'page_info': {},
            'data': {},
            'screenshot': None,
            'error': None,
        }
        
        try:
            # 打开网页
            if not self.goto(url, wait_until=wait_until):
                result['error'] = '打开网页失败'
                return result
            
            result['success'] = True
            result['title'] = self.get_title()
            result['page_info'] = self.get_page_info()
            
            # 抓取指定选择器
            if selectors:
                for name, selector in selectors.items():
                    result['data'][name] = self.get_text(selector)
            
            # 截图
            if screenshot_path:
                if self.screenshot(screenshot_path):
                    result['screenshot'] = screenshot_path
            
        except Exception as e:
            result['error'] = str(e)
        
        return result


# ========== 便捷函数 ==========

def quick_scrape(url: str, selectors: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """
    快速抓取（自动启动和关闭浏览器）
    
    Args:
        url: 目标URL
        selectors: 选择器字典
    
    Returns:
        Dict: 抓取结果
    """
    with XiweiScraper() as scraper:
        return scraper.scrape(url, selectors=selectors)


def quick_screenshot(url: str, path: str, full_page: bool = False) -> bool:
    """
    快速截图（自动启动和关闭浏览器）
    
    Args:
        url: 目标URL
        path: 保存路径
        full_page: 是否全页面
    
    Returns:
        bool: 是否成功
    """
    with XiweiScraper() as scraper:
        if scraper.goto(url):
            return scraper.screenshot(path, full_page=full_page)
        return False


def quick_text(url: str, selector: str = 'body') -> str:
    """
    快速获取页面文本（自动启动和关闭浏览器）
    
    Args:
        url: 目标URL
        selector: CSS选择器
    
    Returns:
        str: 文本内容
    """
    with XiweiScraper() as scraper:
        if scraper.goto(url):
            return scraper.get_text(selector)
        return ''


# ========== 模块自测 ==========

if __name__ == '__main__':
    print("=" * 60)
    print("希薇探针·Playwright通用抓取模块 V1.0 自测")
    print("=" * 60)
    
    output_dir = '/home/user/.super_doubao/super-doubao-runtime/workspace/probe/xiwei/scraper_test'
    os.makedirs(output_dir, exist_ok=True)
    
    # 测试1：使用上下文管理器
    print("\n[测试1] 上下文管理器 + github.com")
    with XiweiScraper() as scraper:
        result = scraper.scrape(
            'https://github.com',
            selectors={'标题': 'h1', '导航': 'nav'},
            screenshot_path=os.path.join(output_dir, 'github.png'),
        )
        print(f"  成功: {result['success']}")
        print(f"  标题: {result['title']}")
        print(f"  页面信息: {json.dumps(result['page_info'], ensure_ascii=False)}")
        print(f"  数据键: {list(result['data'].keys())}")
        print(f"  截图: {result['screenshot']}")
        if result['error']:
            print(f"  错误: {result['error']}")
    
    # 测试2：便捷函数 quick_scrape
    print("\n[测试2] quick_scrape + baidu.com")
    result2 = quick_scrape('https://www.baidu.com', selectors={'标题': 'title'})
    print(f"  成功: {result2['success']}")
    print(f"  标题: {result2['title']}")
    print(f"  页面信息: {json.dumps(result2['page_info'], ensure_ascii=False)}")
    
    # 测试3：便捷函数 quick_text
    print("\n[测试3] quick_text + example.com")
    text = quick_text('https://example.com', 'h1')
    print(f"  H1文本: {text[:100]}")
    
    # 测试4：获取所有链接
    print("\n[测试4] 获取所有链接 + github.com")
    with XiweiScraper() as scraper:
        if scraper.goto('https://github.com'):
            links = scraper.get_links()
            print(f"  链接数量: {len(links)}")
            for link in links[:5]:
                print(f"    - {link['text'][:30]}: {link['url'][:60]}")
    
    # 测试5：页面信息
    print("\n[测试5] 页面信息 + baidu.com")
    with XiweiScraper() as scraper:
        if scraper.goto('https://www.baidu.com'):
            info = scraper.get_page_info()
            print(f"  {json.dumps(info, ensure_ascii=False, indent=2)}")
    
    print("\n" + "=" * 60)
    print("自测完成")
    print("=" * 60)
