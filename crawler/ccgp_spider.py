"""
中国政府采购网爬虫

采集招投标信息
"""

import scrapy
from datetime import datetime
from typing import Generator, Dict, Any
import re


class CCGPSpider(scrapy.Spider):
    """中国政府采购网爬虫"""

    name = "ccgp"
    allowed_domains = ["ccgp.gov.cn"]
    start_urls = [
        "http://www.ccgp.gov.cn/cggg/zygg/",
        "http://www.ccgp.gov.cn/cggg/zygg/gkzb/",  # 公开招标公告
    ]

    custom_settings = {
        'USER_AGENT': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'ROBOTSTXT_OBEY': True,
        'CONCURRENT_REQUESTS': 8,
        'DOWNLOAD_DELAY': 2,
        'FEED_FORMAT': 'json',
        'FEED_URI': 'opportunities_%(time)s.json',
    }

    def parse(self, response):
        """解析列表页"""
        # 提取所有招标公告链接
        # 注意：实际CSS选择器需要根据真实页面调整

        # 示例：提取公告链接（需要根据实际页面调整）
        announcements = response.css('a[href*="gkzb"]::attr(href)').getall()

        for link in announcements:
            if link.startswith('/'):
                link = response.urljoin(link)

            yield response.follow(link, callback=self.parse_announcement)

        # 翻页
        next_page = response.css('a.next_page::attr(href)').get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_announcement(self, response):
        """解析单个公告详情页"""
        # 提取公告信息（需要根据实际页面结构调整）

        # 标题
        title = response.css('h1::text').get('').strip()

        # 提取地区、行业等信息
        content = response.css('.vF_detail_content').get('')

        # 解析预算
        budget = self._extract_budget(content)

        # 解析地区
        region, province, city = self._extract_region(content)

        # 解析采购方
        purchaser = self._extract_purchaser(content)

        # 解析截止日期
        deadline = self._extract_deadline(content)

        yield {
            'title': title,
            'region': region,
            'province': province,
            'city': city,
            'industry': self._extract_industry(title + content),
            'sector': '',
            'budget': budget,
            'budget_range_min': budget * 0.9 if budget else 0,
            'budget_range_max': budget * 1.1 if budget else 0,
            'procurement_method': self._extract_procurement_method(title),
            'project_type': '',
            'purchaser': purchaser,
            'purchaser_type': self._classify_purchaser(purchaser),
            'publish_date': datetime.now().strftime('%Y-%m-%d'),
            'deadline': deadline,
            'source': '中国政府采购网',
            'source_url': response.url,
            'content': content[:500],  # 保存前500字
        }

    def _extract_budget(self, text: str) -> float:
        """提取预算金额"""
        # 匹配：500万元、5000000元、500万等
        patterns = [
            r'预算[：:]\s*(\d+(?:\.\d+)?)\s*万',
            r'(\d+(?:\.\d+)?)\s*万[元元]',
            r'预算[：:]\s*(\d+(?:\.\d+)?)\s*元',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                amount = float(match.group(1))
                # 如果是万元，转换为元
                if '万' in pattern:
                    amount *= 10000
                return amount

        return 0

    def _extract_region(self, text: str) -> tuple:
        """提取地区信息"""
        # 省份映射
        provinces = ['北京', '上海', '天津', '重庆', '河北', '山西', '内蒙古', '辽宁',
                    '吉林', '黑龙江', '江苏', '浙江', '安徽', '福建', '江西', '山东',
                    '河南', '湖北', '湖南', '广东', '广西', '海南', '四川', '贵州',
                    '云南', '西藏', '陕西', '甘肃', '青海', '宁夏', '新疆']

        for province in provinces:
            if province in text:
                # 尝试提取城市
                city = ''
                city_pattern = rf'{province}([市州区])([^市州区]{1,3})?'
                city_match = re.search(city_pattern, text)
                if city_match:
                    city = city_match.group(2) or city_match.group(1)

                return (province, province, city)

        return ('', '', '')

    def _extract_purchaser(self, text: str) -> str:
        """提取采购方"""
        patterns = [
            r'采购人[：:]\s*([^\n\r]{2,50})',
            r'采购单位[：:]\s*([^\n\r]{2,50})',
            r'招标人[：:]\s*([^\n\r]{2,50})',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()

        return ''

    def _classify_purchaser(self, purchaser: str) -> str:
        """分类采购方类型"""
        if not purchaser:
            return '未知'

        if any(keyword in purchaser for keyword in ['政府', '委员会', '局', '厅']):
            return '政府'
        elif any(keyword in purchaser for keyword in ['医院', '学校', '大学']):
            return '事业单位'
        else:
            return '企业'

    def _extract_deadline(self, text: str) -> str:
        """提取截止日期"""
        patterns = [
            r'截止时间[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
            r'投标截止时间[：:]\s*(\d{4}年\d{1,2}月\d{1,2}日)',
            r'截止[：:]\s*(\d{4}-\d{1,2}-\d{1,2})',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)

        return ''

    def _extract_industry(self, text: str) -> str:
        """提取行业分类"""
        industries = {
            '智慧城市': ['智慧城市', '智慧化', '数字城市'],
            '医疗信息化': ['医疗', '医院', '卫生', '健康'],
            '智慧交通': ['交通', '运输', '公路'],
            '智慧教育': ['教育', '学校', '校园'],
            '安防监控': ['安防', '监控', '治安'],
            '数据中心': ['数据中心', '机房', 'IDC'],
            '政务信息化': ['政务', '政府', 'OA'],
        }

        text_lower = text.lower()
        for industry, keywords in industries.items():
            if any(kw in text for kw in keywords):
                return industry

        return '其他'


# 运行爬虫的辅助函数
def run_spider(output_file: str = 'opportunities.json'):
    """运行爬虫并保存结果"""
    import scrapy.crawler
    from scrapy.utils.project import get_project_settings

    settings = get_project_settings()
    settings.set('FEED_URI', output_file)

    process = scrapy.crawler.CrawlerProcess(settings)
    process.crawl(CCGPSpider)
    process.start()


if __name__ == '__main__':
    run_spider()
