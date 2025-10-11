import scrapy
from scrapy.crawler import CrawlerProcess


#spider 1 (Bachelor)
class DataScienceSpider(scrapy.Spider):
    name = "datascience_bachelor_spider"
    allowed_domains = ["www.uc3m.es"]
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]

    def parse(self, response):
        url = response.xpath('//span[contains(text(), "Web Analytics")]/parent::a/@href').get()
        print("\n Web Analytics link ")
        print(response.urljoin(url))


# spider 2 (Web Analytics course)
class DatascienceBachelorSpiderMilestone2Spider(scrapy.Spider):
    name = "datascience_bachelor_spider_milestone2"
    allowed_domains = ["www.uc3m.es"]
    start_urls = ["https://aplicaciones.uc3m.es/cpa/generaFicha?est=350&plan=566&asig=16507&&anio=2025&idioma=2"]

    def parse(self, response):
        description = response.xpath(
            'normalize-space(//div[contains(text(), "Description of contents")]/following-sibling::*/div/text())'
        ).getall()
        print("\n Web Analytics Description of contents ")
        print(description)


# run both spiders in one process
if __name__ == "__main__":
    process = CrawlerProcess()
    process.crawl(DataScienceSpider)
    process.crawl(DatascienceBachelorSpiderMilestone2Spider)
    process.start()
