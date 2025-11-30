# b) Instead of printing the results (from Milestone 1 and 2), save them in a file.
# modify spiders in run_spiders.py file using yield instead of print

# run_spiders.py
import scrapy
from scrapy.crawler import CrawlerProcess


#spider 1
class DataScienceSpider(scrapy.Spider):
    name = "datascience_bachelor_spider"
    allowed_domains = ["www.uc3m.es"]
    start_urls = ["https://www.uc3m.es/bachelor-degree/data-science"]

    def parse(self, response):
        url = response.xpath('//span[contains(text(), "Web Analytics")]/parent::a/@href').get()
        yield {
                "spider": self.name,
                "web_analytics_link": response.urljoin(url),
            }



# spider 2
class DatascienceBachelorSpiderMilestone2Spider(scrapy.Spider):
    name = "datascience_bachelor_spider_milestone2"
    allowed_domains = ["www.uc3m.es"]
    start_urls = [
        "https://aplicaciones.uc3m.es/cpa/generaFicha?est=350&plan=566&asig=16507&&anio=2025&idioma=2"
    ]

    def parse(self, response):
        description = response.xpath(
            'normalize-space(//div[contains(text(), "Description of contents")]/following-sibling::*/div/text())'
        ).getall()
        yield {
            "spider": self.name,
            "description_of_contents": description,
        }

# save results in JSON
if __name__ == "__main__":
    process = CrawlerProcess(settings={
        "FEEDS": {
            "output.json": {"format": "json"}
        }
    })

    process.crawl(DataScienceSpider)
    process.crawl(DatascienceBachelorSpiderMilestone2Spider)
    process.start()