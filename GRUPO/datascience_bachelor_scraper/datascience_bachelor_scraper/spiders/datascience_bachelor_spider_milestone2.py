import scrapy
from scrapy.crawler import CrawlerProcess

class DatascienceBachelorSpiderMilestone2Spider(scrapy.Spider):
    name = "datascience_bachelor_spider_milestone2"
    allowed_domains = ["www.uc3m.es"]
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]

    def parse(self, response):
        url=response.xpath('//span[contains(text(), "Web Analytics")]/parent::a/@href').getall()
        print(url)


class DatascienceBachelorSpiderMilestone2SpiderAnalytics(scrapy.Spider):
    name = 'datascience_bachelor_spider_milestone2_analytics'
    allowed_domains = ['www.uc3m.es']
    start_urls = ['https://aplicaciones.uc3m.es/cpa/generaFicha?est=350&plan=566&asig=16507&&anio=2025&idioma=2']

    def parse(self, response):
      title=response.xpath('normalize-space(//div[contains(text(), "Description of contents")]/following-sibling::*/div/text())').extract()
      # normalize-space removes \n and \t
      print(title)

process = CrawlerProcess()
process.crawl(DatascienceBachelorSpiderMilestone2Spider)
process.crawl(DatascienceBachelorSpiderMilestone2SpiderAnalytics)
process.start()