from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from typing import Literal

def setup_driver(headless=True):
    """Initialize the Chrome driver with optional headless mode."""
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )
    return driver


def wait_for_elements(driver, selector, timeout=10):
    """Wait until elements are present in the DOM."""
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
    )


def extract_data(driver, selector_schema: dict, url: str, max_k=5, timeout=10):
    """Extract structured data from the page using the selector schema."""
    driver.get(url)

    raw_data = {}

    # First collect all values grouped by selector key
    for key, rule in selector_schema.items():
        if isinstance(rule, str):
            selector = rule
            attr = None
        elif isinstance(rule, tuple) and len(rule) == 2:
            selector, attr = rule
        else:
            raise ValueError(f"Invalid selector rule for key '{key}'")

        try:
            elements = wait_for_elements(driver, selector, timeout)
            if attr:
                values = [
                    el.get_attribute(attr).strip()
                    for el in elements
                    if el.get_attribute(attr)
                ]
            else:
                values = [el.text.strip() for el in elements if el.text.strip()]
            if max_k is not None:
                values = values[:max_k]
            raw_data[key] = values
        except Exception as e:
            print(f"✖ Failed to extract for key '{key}': {e}")
            raw_data[key] = []

    # Determine the number of result rows by the longest list
    max_len = max(len(v) for v in raw_data.values()) if raw_data else 0
    results = []

    for i in range(max_len):
        entry = {}
        for key in selector_schema:
            values = raw_data.get(key, [])
            entry[key] = values[i] if i < len(values) else None
        results.append(entry)

    return results


def clean_data(data: list[dict[str, str | int | float | None]]):
    cleaned_data = []

    for entry in data:
        if any([value is None for value in entry.values()]):
            continue
        # Else, add a copy of the dict
        cleaned_data.append(entry.copy())

    return cleaned_data


def scrape_url(
    url: str, selectors: dict[str, str | tuple[str, str]], max_k: int=3, rm_na: bool = True
) -> (tuple[Literal[True], list[dict[str, str]]] | tuple[Literal[False], str]):
    driver = setup_driver(headless=True)
    try:
        data = extract_data(driver, selectors, url, max_k)
        if rm_na:
            data = clean_data(data)
        result = True, data
    except Exception as e:
        result = False, str(e)
    finally:
        driver.quit()
        return result


if __name__ == "__main__":
    # Example usage
    URL = "https://www.youtube.com/results?search_query=gulaab+mitraz"
    SELECTORS = {
        "title": "#video-title > yt-formatted-string",
        "description": "#dismissible > div > div.metadata-snippet-container.style-scope.ytd-video-renderer.style-scope.ytd-video-renderer > yt-formatted-string > span:nth-child(3)",
        "url": ("a#video-title", "href"),
    }
    success, response = scrape_url(URL, SELECTORS)
    if success:
        for data in response:
            print(data)
    else:
        print("[ERROR]: ", response)
