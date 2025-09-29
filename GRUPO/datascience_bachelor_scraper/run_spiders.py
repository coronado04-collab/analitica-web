from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

if __name__ == "__main__":
    process = CrawlerProcess(get_project_settings())
    process.crawl("datascience_bachelor_spider")
    process.crawl("datascience_bachelor_spider_milestone2_analytics")
    process.start()