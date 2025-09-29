import scrapy

class DataScienceSpider(scrapy.Spider):
    name = "datascience_bachelor_spider"
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]

    #Inside spider
    def parse(self, response):
        title=response.xpath('//*[contains(text(), "Year 1 - Semester 1")]/parent::*/table').getall()
        print(title)