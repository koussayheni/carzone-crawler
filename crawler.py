#!/usr/bin/env python3
"""
Crawler pour carzone.ie avec Selenium
"""

import os
import sys
import time
import logging
from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
from collections import deque
import signal
import argparse
import random

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

class CarzoneCrawler:
    def __init__(self, start_url, proxy_url=None, max_pages=200, output_dir="./pages"):
        self.start_url = start_url
        self.base_domain = urlparse(start_url).netloc
        self.max_pages = max_pages
        self.output_dir = output_dir
        self.visited_urls = set()
        self.url_queue = deque([start_url])
        self.pages_crawled = 0
        self.start_time = None
        self.driver = self._create_driver(proxy_url)
        
        os.makedirs(self.output_dir, exist_ok=True)
        logger.info(f"Répertoire de sortie: {self.output_dir}")
        
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def _create_driver(self, proxy_url):
        """Crée un driver Chrome avec options"""
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")  # Mode sans interface
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # User-Agent réaliste
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        if proxy_url:
            chrome_options.add_argument(f'--proxy-server={proxy_url}')
            logger.info(f"Proxy configuré: {proxy_url}")
        
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    
    def extract_car_links(self):
        """Extrait les liens des voitures après chargement JavaScript"""
        car_links = set()
        
        try:
            # Attendre que les annonces chargent
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/car/'], a[href*='/used-cars/']"))
            )
            
            # Scroll pour charger plus d'annonces
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            for i in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height == last_height:
                    break
                last_height = new_height
            
            # Trouver tous les liens
            links = self.driver.find_elements(By.TAG_NAME, "a")
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if href and 'carzone.ie' in href:
                        if any(x in href for x in ['/car/', '/used-cars/', '/details/', '/vehicle/']):
                            car_links.add(href.split('#')[0])
                except:
                    continue
            
            logger.info(f"Trouvé {len(car_links)} liens de voitures")
            
        except TimeoutException:
            logger.warning("Timeout en attendant le chargement")
        except Exception as e:
            logger.error(f"Erreur extraction: {e}")
        
        return list(car_links)
    
    def save_page(self, url, content, page_number):
        try:
            parsed_url = urlparse(url)
            path = parsed_url.path.strip('/').replace('/', '_')
            if not path:
                path = 'home'
            
            filename = f"{page_number:03d}_{path}.html"
            if len(filename) > 200:
                filename = f"{page_number:03d}_{hash(url)}.html"
            
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"<!-- URL: {url} -->\n")
                f.write(f"<!-- Date: {time.strftime('%Y-%m-%d %H:%M:%S')} -->\n")
                f.write(content)
            
            logger.info(f"✓ Page {page_number} sauvegardée: {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur sauvegarde: {e}")
            return False
    
    def crawl_page(self, url):
        try:
            logger.info(f"[{self.pages_crawled + 1}/{self.max_pages}] {url}")
            
            # Charger la page avec Selenium
            self.driver.get(url)
            time.sleep(3)  # Laisser le JavaScript charger
            
            # Récupérer le HTML après JavaScript
            page_source = self.driver.page_source
            
            if self.save_page(url, page_source, self.pages_crawled + 1):
                self.pages_crawled += 1
                
                # Extraire les liens
                if self.pages_crawled < self.max_pages:
                    new_links = self.extract_car_links()
                    for link in new_links[:20]:
                        if link not in self.visited_urls and link not in self.url_queue:
                            self.url_queue.append(link)
                    
                    logger.info(f"File d'attente: {len(self.url_queue)} URLs")
                
                return True
            
        except Exception as e:
            logger.error(f"Erreur sur {url}: {e}")
            time.sleep(5)
        
        return False
    
    def crawl(self):
        logger.info(f"Démarrage du crawl depuis {self.start_url}")
        logger.info(f"Objectif: {self.max_pages} pages")
        
        self.start_time = time.time()
        
        while self.url_queue and self.pages_crawled < self.max_pages:
            url = self.url_queue.popleft()
            
            if url in self.visited_urls:
                continue
                
            self.visited_urls.add(url)
            self.crawl_page(url)
            
            # Pause entre les pages
            if self.pages_crawled % 5 == 0:
                pause = random.uniform(3, 7)
                logger.info(f"Pause de {pause:.1f}s...")
                time.sleep(pause)
        
        self.driver.quit()
        
        elapsed = time.time() - self.start_time
        logger.info("=" * 50)
        logger.info(f"Crawl terminé en {elapsed:.2f} secondes")
        logger.info(f"Pages crawllées: {self.pages_crawled}/{self.max_pages}")
        
        return self.pages_crawled
    
    def signal_handler(self, signum, frame):
        logger.info(f"\nInterruption. Pages crawllées: {self.pages_crawled}")
        if hasattr(self, 'driver'):
            self.driver.quit()
        sys.exit(0)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default=os.environ.get('START_URL', 'https://www.carzone.ie/used-cars'))
    parser.add_argument('--proxy', default=os.environ.get('HTTP_PROXY'))
    parser.add_argument('--max-pages', type=int, default=int(os.environ.get('MAX_PAGES', '200')))
    parser.add_argument('--output-dir', default=os.environ.get('OUTPUT_DIR', '/data'))
    
    args = parser.parse_args()
    
    logger.info("=" * 50)
    logger.info("CONFIGURATION DU CRAWLER")
    logger.info("=" * 50)
    logger.info(f"URL: {args.url}")
    logger.info(f"Pages max: {args.max_pages}")
    logger.info(f"Proxy: {args.proxy if args.proxy else 'Aucun'}")
    logger.info(f"Sortie: {args.output_dir}")
    logger.info("=" * 50)
    
    crawler = CarzoneCrawler(
        start_url=args.url,
        proxy_url=args.proxy,
        max_pages=args.max_pages,
        output_dir=args.output_dir
    )
    
    try:
        pages = crawler.crawl()
        sys.exit(0 if pages >= args.max_pages else 1)
    except Exception as e:
        logger.error(f"Erreur: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()