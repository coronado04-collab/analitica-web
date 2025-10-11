import scrapy


# a) Obtain the link to Web Analytics course by finding the corresponding href.

class DataScienceSpider(scrapy.Spider):
    name = "datascience_bachelor_spider"
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]
    domains = ["www.uc3m.es"]

    def parse(self, response):
        url=response.xpath('//span[contains(text(), "Web Analytics")]/parent::a/@href').getall()
        print(url)

