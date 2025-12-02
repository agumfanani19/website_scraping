import os 
from playwright.sync_api import sync_playwright
import csv


class TokopediaScrapper:
    def __init__(self, url : str = "https://tokopedia.com/", headless : bool = False):
        self.url = url
        self.headless = headless
        self.playwright = None
        self.page = None
        self.context = None
        self.browser = None
    
    def launch_browser(self):
        """Launch browser and create context/page"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        self.context = self.browser.new_context(
            storage_state = "state.json" if os.path.exists("state.json") else None
        )
        self.context.set_default_timeout(10_000)
        self.context.set_default_navigation_timeout(90_000)
        self.page = self.context.new_page()
        self.page.goto(self.url)
        self.page.wait_for_timeout(1000)

    def search_product(self, query: str):
        """Search for a product"""
        try:
            self.page.mouse.click(10,10)
        except:
            pass

        search_input = self.page.locator("input[type='search']")
        search_input.fill(query)
        search_input.press("Enter")
        self.page.wait_for_timeout(1000)



    def load_more_products(self, max_scrolls: int = 3):
        for i in range(max_scrolls):
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            self.page.wait_for_load_state("domcontentloaded")

            load_button = self.page.locator("button", has_text="Muat Lebih Banyak")
            if load_button.is_visible():
                load_button.click()
                self.page.wait_for_timeout(1000)

        up_button = self.page.locator("div[class='css-1ghtkab']")
        up_button.click()

    def scroll_page(self, page_height : int = 300, multiplier : int = 0):
        height = page_height * multiplier
        self.page.evaluate(f"window.scrollTo(0,{height})")

    def _safe_text_content(self, locator):
        """Helper method you were missing"""
        if locator.is_visible():
            return locator.text_content() or ""
        return ""

    def extract_product_data(self, product):
        """Extract data form a single product"""
        # Products Link
        link = product.locator("a[class='Ui5-B4CDAk4Cv-cjLm4o0g== XeGJAOdlJaxl4+UD3zEJLg==']")
        prod_link = link.get_attribute("href") or ""

        # Products Name
        prod_name = self._safe_text_content(product.locator("div[class='SzILjt4fxHUFNVT48ZPhHA==']"))

        # Products Price
        price = product.locator("div[class='pBlp2erqYHW+p5z-rsznAA==']").locator("> div")
        prod_price = self._safe_text_content(price.nth(0))
        prod_price_alt = self._safe_text_content(price.nth(1))

        # Products Rating
        prod_rating = self._safe_text_content(product.locator("div[class='_8BRsFZmjhjt-Zm-1rWcg2w==']"))

        # Product Sold
        prod_sold = self._safe_text_content(product.locator("span[class='u6SfjDD2WiBlNW7zHmzRhQ==']"))
        
        # Seller info
        prod_3 = product.locator("div[class='_1yoE8Ml3qwvn-r+EZ5hlbA==']")
        prod_seller = self._safe_text_content(prod_3.locator("span").nth(0))
        prod_loc = self._safe_text_content(prod_3.locator("span").nth(1))

        return [prod_link, prod_name, prod_price, prod_price_alt, prod_rating, 
                prod_sold, prod_seller, prod_loc]

    def scrape_products(self, search_query:str, output_file:str = 'output.csv'):
        """Main scraping function"""
        self.launch_browser()
        self.search_product(search_query)
        self.load_more_products()
        
        ## start scraping the products
        container = self.page.locator("div[data-testid='divSRPContentProducts']")
        mini_container = container.locator("> div")
        container_count = mini_container.count()

        # write header if the file is new
        file_exists = os.path.exists(output_file)

        with open(output_file, 'a', newline = '', encoding = 'utf-8') as file:
            writer = csv.writer(file)
            if not file_exists:
                writer.writerow(['link', 'name', 'price', 'price_alt', 'rating', 'sold', 'seller', 'location'])

            for i in range(container_count):
                self.scroll_page(multiplier = i)

                products = mini_container.nth(i).locator("> div")
                products_count = products.count()

                for j in range(products_count):
                    product = products.nth(j)
                    product.wait_for(state="visible")

                    row = self.extract_product_data(product)
                    writer.writerow(row)
                    self.page.wait_for_timeout(1000)
        
        self.close()

    def close(self):
        """Close browser"""
        if self.page:
            self.page.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()

# Call Function
if __name__ == "__main__":
    scraper = TokopediaScrapper(headless=False)
    scraper.scrape_products("macbook")