import scrapy


class DatascienceBachelorSpiderMilestone2Spider(scrapy.Spider):
    name = "datascience_bachelor_spider_milestone2"
    allowed_domains = ["www.uc3m.es"]
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]

    def parse(self, response):
        pass
