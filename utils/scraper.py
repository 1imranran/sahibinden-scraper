import asyncio
import logging
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from playwright.async_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError, async_playwright

from utils.database import DatabaseHandler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_URL = "https://www.sahibinden.com"
STATE_DIR = Path(os.getenv("PLAYWRIGHT_STATE_DIR", ".playwright-state"))
DEFAULT_USER_AGENT = os.getenv(
    "PLAYWRIGHT_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
)
CHALLENGE_KEYWORDS = [
    "cloudflare",
    "attention required",
    "verify you are human",
    "robot olmadığınızı",
    "captcha",
    "challenge",
    "403 forbidden",
    "too many requests",
]
MOTOR_SELECTORS = {
    "1.3": 'a[data-value="51977"].js-attribute.facetedCheckbox',
    "1300": 'a[data-value="51977"].js-attribute.facetedCheckbox',
    "1300cm3": 'a[data-value="51977"].js-attribute.facetedCheckbox',
    "1300cm3ekadar": 'a[data-value="51977"].js-attribute.facetedCheckbox',
    "1.5": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
    "1.6": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
    "1301-1600": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
    "1301-1600cm3": 'a[data-value="1118042"].js-attribute.facetedCheckbox',
    "1.8": 'a[data-value="51979"].js-attribute.facetedCheckbox',
    "1601-1800": 'a[data-value="51979"].js-attribute.facetedCheckbox',
    "1601-1800cm3": 'a[data-value="51979"].js-attribute.facetedCheckbox',
    "2.0": 'a[data-value="51980"].js-attribute.facetedCheckbox',
    "1801-2000": 'a[data-value="51980"].js-attribute.facetedCheckbox',
    "1801-2000cm3": 'a[data-value="51980"].js-attribute.facetedCheckbox',
}
TRANSMISSION_SELECTORS = {
    "manuel": 'a[data-value="32467"].js-attribute.facetedCheckbox',
    "otomatik": 'a[data-value="32466"].js-attribute.facetedCheckbox',
}


def normalize_motor_value(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return value.lower().replace(" ", "").replace("'", "")


def normalize_int(value: str) -> int:
    digits = "".join(character for character in value if character.isdigit())
    return int(digits) if digits else 0


def is_challenge_content(content: str) -> bool:
    lowered = content.lower()
    return any(keyword in lowered for keyword in CHALLENGE_KEYWORDS)


async def jitter_sleep(base: float = 1.0, spread: float = 0.75):
    await asyncio.sleep(base + random.uniform(0, spread))


async def accept_cookies(page: Page):
    selectors = [
        'button:has-text("Tüm Çerezleri Kabul Et")',
        'button:has-text("Kabul Et")',
        '#onetrust-accept-btn-handler',
    ]
    for selector in selectors:
        locator = page.locator(selector)
        if await locator.count():
            try:
                await locator.first.click(timeout=2000)
                await jitter_sleep(0.5, 0.5)
                return
            except Exception:
                continue


async def ensure_not_blocked(page: Page, context_message: str):
    title = (await page.title() or "").strip()
    content = await page.content()
    status_hint = f"{title} / {page.url}"
    if is_challenge_content(f"{title}\n{content}"):
        raise RuntimeError(f"Challenge algılandı ({context_message}): {status_hint}")


async def wait_for_results(page: Page):
    await page.wait_for_load_state("domcontentloaded")
    await page.wait_for_timeout(750)
    try:
        await page.wait_for_selector('tr.searchResultsItem[data-id]', timeout=15000)
    except PlaywrightTimeoutError:
        await ensure_not_blocked(page, "sonuç listesi beklenirken")
        raise


async def goto_with_retry(page: Page, url: str, context_message: str, retries: int = 2):
    last_error = None
    for attempt in range(retries + 1):
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            await ensure_not_blocked(page, context_message)
            return
        except Exception as error:
            last_error = error
            if attempt >= retries:
                break
            await jitter_sleep(1.5 * (attempt + 1), 1.0)
    raise RuntimeError(f"{context_message} başarısız: {last_error}")


async def click_if_visible(page: Page, selector: str, timeout: int = 3000) -> bool:
    locator = page.locator(selector)
    try:
        if not await locator.count():
            return False
        await locator.first.wait_for(state="visible", timeout=timeout)
        await locator.first.click()
        await jitter_sleep(0.4, 0.4)
        return True
    except Exception:
        return False


async def prepare_search_page(
    page: Page,
    arama: str,
    yil_min: Optional[str] = None,
    yil_max: Optional[str] = None,
    motor_hacmi: Optional[str] = None,
    vites: Optional[str] = None,
):
    await goto_with_retry(page, BASE_URL, "ana sayfa açılırken")
    await accept_cookies(page)

    search_box = page.locator("#searchText")
    await search_box.wait_for(timeout=15000)
    await search_box.fill(arama)
    await jitter_sleep(0.4, 0.6)
    await search_box.press("Enter")
    await page.wait_for_load_state("domcontentloaded")
    await jitter_sleep(1.0, 0.8)

    suggestion = page.locator("li.first-child.ui-menu-item a")
    if await suggestion.count():
        try:
            await suggestion.first.click(timeout=3000)
            await page.wait_for_load_state("domcontentloaded")
            await jitter_sleep(0.8, 0.6)
        except Exception:
            pass

    category_link = page.locator("#searchCategoryContainer div div ul li:first-child a")
    if await category_link.count():
        try:
            await category_link.first.click(timeout=3000)
            await page.wait_for_load_state("domcontentloaded")
            await jitter_sleep(0.8, 0.6)
        except Exception:
            pass

    await click_if_visible(page, 'a.paging-size.Limit50Passive[title="50"]')

    if yil_min:
        year_min_input = page.locator('input[name="a5_min"]')
        if await year_min_input.count():
            await year_min_input.first.fill(str(yil_min))
    if yil_max:
        year_max_input = page.locator('input[name="a5_max"]')
        if await year_max_input.count():
            await year_max_input.first.fill(str(yil_max))

    normalized_motor = normalize_motor_value(motor_hacmi)
    motor_selector = MOTOR_SELECTORS.get(normalized_motor or "")
    if motor_selector:
        await click_if_visible(page, motor_selector)

    transmission_selector = TRANSMISSION_SELECTORS.get((vites or "").strip().lower())
    if transmission_selector:
        await click_if_visible(page, transmission_selector)

    filter_apply = page.locator("button.js-manual-search-button")
    if await filter_apply.count():
        try:
            await filter_apply.first.click(timeout=3000)
            await page.wait_for_load_state("domcontentloaded")
            await jitter_sleep(1.0, 0.8)
        except Exception:
            pass

    await wait_for_results(page)


async def discover_listing_pages(page: Page, max_pages: Optional[int] = None) -> List[str]:
    urls: List[str] = []
    seen = set()

    while True:
        current_url = page.url
        if current_url not in seen:
            seen.add(current_url)
            urls.append(current_url)

        if max_pages and len(urls) >= max_pages:
            break

        next_button = page.locator('a.prevNextBut[title="Sonraki"]')
        if not await next_button.count():
            break

        href = await next_button.first.get_attribute("href")
        if not href:
            break

        next_url = urljoin(BASE_URL, href)
        if next_url in seen:
            break

        await goto_with_retry(page, next_url, "sonraki sayfaya geçerken")
        await wait_for_results(page)

    return urls


def parse_listing_html(html_content: str, motor_hacmi: Optional[str] = None) -> List[Dict[str, Any]]:
    soup = BeautifulSoup(html_content, "html.parser")
    ilanlar = soup.select('tr.searchResultsItem[data-id]')
    records: List[Dict[str, Any]] = []
    normalized_motor_filter = normalize_motor_value(motor_hacmi)

    for ilan in ilanlar:
        try:
            img_tag = ilan.select_one('td.searchResultsLargeThumbnail img')
            resim_url = (
                img_tag.get("src")
                or img_tag.get("data-src")
                or img_tag.get("srcset", "").split(" ")[0]
                if img_tag
                else "N/A"
            )

            tag_attrs = ilan.select('td.searchResultsTagAttributeValue')
            marka = tag_attrs[0].text.strip() if len(tag_attrs) > 0 else "N/A"
            model = tag_attrs[1].text.strip() if len(tag_attrs) > 1 else "N/A"
            motor = tag_attrs[2].text.strip() if len(tag_attrs) > 2 else "N/A"

            if normalized_motor_filter and normalized_motor_filter not in normalize_motor_value(motor):
                continue

            baslik_tag = ilan.select_one('td.searchResultsTitleValue a.classifiedTitle')
            baslik = baslik_tag.text.strip() if baslik_tag else "N/A"

            attr_vals = ilan.select('td.searchResultsAttributeValue')
            yil = normalize_int(attr_vals[0].text.strip()) if len(attr_vals) > 0 else 0
            kilometre = normalize_int(attr_vals[1].text.strip()) if len(attr_vals) > 1 else 0
            renk = attr_vals[2].text.strip() if len(attr_vals) > 2 else "N/A"

            fiyat_tag = ilan.select_one('td.searchResultsPriceValue div.classified-price-container span')
            fiyat = normalize_int(fiyat_tag.text.strip()) if fiyat_tag else 0

            tarih_tag = ilan.select_one('td.searchResultsDateValue')
            if tarih_tag:
                tarih = " ".join(span.text.strip() for span in tarih_tag.select("span") if span.text.strip()) or tarih_tag.text.strip()
            else:
                tarih = "N/A"

            sehir_tag = ilan.select_one('td.searchResultsLocationValue')
            sehir = " ".join(sehir_tag.stripped_strings).replace(" ", "/") if sehir_tag else "N/A"

            records.append(
                {
                    "baslik": baslik,
                    "marka": marka,
                    "model": model,
                    "motor": motor,
                    "renk": renk,
                    "yil": yil,
                    "kilometre": kilometre,
                    "fiyat": fiyat,
                    "tarih": tarih,
                    "adres": sehir,
                    "resim_url": resim_url,
                }
            )
        except Exception as error:
            logger.warning("Bir ilan parse edilirken hata oluştu: %s", error)
            continue

    return records


async def scrape_results_page(page: Page, url: str, motor_hacmi: Optional[str] = None) -> List[Dict[str, Any]]:
    await goto_with_retry(page, url, f"sonuç sayfası açılırken: {url}")
    await wait_for_results(page)
    html_content = await page.content()
    await ensure_not_blocked(page, "HTML parse öncesi")
    return parse_listing_html(html_content, motor_hacmi=motor_hacmi)


async def db_writer(queue: asyncio.Queue, summary: Dict[str, int]):
    db = DatabaseHandler()
    try:
        while True:
            records = await queue.get()
            if records is None:
                queue.task_done()
                break
            if records:
                inserted = db.insert_many(records)
                summary["records_inserted"] += inserted
            queue.task_done()
    finally:
        db.close()


async def worker(
    worker_id: int,
    context: BrowserContext,
    url_queue: asyncio.Queue,
    write_queue: asyncio.Queue,
    summary: Dict[str, int],
    motor_hacmi: Optional[str] = None,
):
    page = await context.new_page()
    try:
        while True:
            url = await url_queue.get()
            if url is None:
                url_queue.task_done()
                break
            try:
                records = await scrape_results_page(page, url, motor_hacmi=motor_hacmi)
                summary["pages_scraped"] += 1
                summary["records_found"] += len(records)
                await write_queue.put(records)
            except Exception as error:
                logger.error("Worker %s sayfa işleyemedi (%s): %s", worker_id, url, error)
            finally:
                url_queue.task_done()
                await jitter_sleep(0.4, 0.5)
    finally:
        await page.close()


async def scrape_sahibinden(
    arama: str,
    yil_min: Optional[str] = None,
    yil_max: Optional[str] = None,
    motor_hacmi: Optional[str] = None,
    vites: Optional[str] = None,
    concurrency: int = 10,
    max_pages: Optional[int] = None,
    headless: bool = False,
) -> Dict[str, int]:
    summary = {
        "pages_discovered": 0,
        "pages_scraped": 0,
        "records_found": 0,
        "records_inserted": 0,
    }

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            user_data_dir=str(STATE_DIR.resolve()),
            headless=headless,
            viewport={"width": 1440, "height": 960},
            locale="tr-TR",
            timezone_id="Europe/Istanbul",
            user_agent=DEFAULT_USER_AGENT,
        )

        try:
            seed_page = context.pages[0] if context.pages else await context.new_page()
            await prepare_search_page(
                seed_page,
                arama=arama,
                yil_min=yil_min,
                yil_max=yil_max,
                motor_hacmi=motor_hacmi,
                vites=vites,
            )
            discovered_urls = await discover_listing_pages(seed_page, max_pages=max_pages)
            summary["pages_discovered"] = len(discovered_urls)

            url_queue: asyncio.Queue = asyncio.Queue()
            write_queue: asyncio.Queue = asyncio.Queue()

            for url in discovered_urls:
                await url_queue.put(url)

            worker_count = min(max(1, concurrency), max(1, len(discovered_urls)))
            workers = [
                asyncio.create_task(worker(index + 1, context, url_queue, write_queue, summary, motor_hacmi))
                for index in range(worker_count)
            ]
            writer_task = asyncio.create_task(db_writer(write_queue, summary))

            for _ in workers:
                await url_queue.put(None)

            await url_queue.join()
            await write_queue.put(None)
            await write_queue.join()
            await asyncio.gather(*workers)
            await writer_task
            return summary
        finally:
            await context.close()


async def main(arama, yıl_min=None, yıl_max=None, motor_hacmi=None, vites=None):
    return await scrape_sahibinden(
        arama=arama,
        yil_min=yıl_min,
        yil_max=yıl_max,
        motor_hacmi=motor_hacmi,
        vites=vites,
    )
