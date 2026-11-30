import re
import scrapy
from scrapy.exceptions import DropItem

class CleanPipeline:
    def process_item(self, item, spider):
        # Convert currency text such as £12.34 to float 12.34
        price_text = str(item.get("price", "0")).replace(",", "")
        price_match = re.search(r"[0-9]+(?:\.[0-9]+)?", price_text)
        item["price"] = float(price_match.group()) if price_match else 0.0

        # Extract available quantity, e.g. In stock (22 available)
        availability = item.get("availability", "")
        stock_match = re.search(r"\((\d+) available\)", availability)
        item["stock"] = int(stock_match.group(1)) if stock_match else 0

        rating_map = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
        item["rating"] = rating_map.get(item.get("rating"), 0)
        return item


class BudgetPipeline:
    def process_item(self, item, spider):
        if item["price"] > 50:
            raise DropItem("Book costs more than £50: " + item["title"])
        return item


class MysterySpider(scrapy.Spider):
    name = "mystery"
    start_urls = [
        "https://books.toscrape.com/catalogue/category/books/mystery_3/index.html"
    ]

    custom_settings = {
        "USER_AGENT": "DataViz course lab (Preston University)",
        "ROBOTSTXT_OBEY": True,
        "DOWNLOAD_DELAY": 0.5,
        "LOG_LEVEL": "WARNING",
        "HTTPCACHE_ENABLED": True,
        "ITEM_PIPELINES": {
            "mystery_spider.CleanPipeline": 300,
            "mystery_spider.BudgetPipeline": 400
        }
    }

    def parse(self, response):
        for book in response.css("article.product_pod"):
            link = book.css("h3 a::attr(href)").get()
            classes = book.css("p.star-rating::attr(class)").get()
            rating_word = classes.split()[-1] if classes else "Unknown"
            yield response.follow(
                link, callback=self.parse_book,
                cb_kwargs={"rating": rating_word}
            )

        next_page = response.css("li.next a::attr(href)").get()
        if next_page:
            yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response, rating):
        yield {
            "title": response.css("div.product_main h1::text").get(),
            "price": response.css("div.product_main p.price_color::text").get(),
            "upc": response.xpath(
                '//th[normalize-space()="UPC"]/following-sibling::td[1]/text()'
            ).get(),
            "availability": " ".join(
                response.css("div.product_main p.availability::text").getall()
            ).strip(),
            "rating": rating
        }
