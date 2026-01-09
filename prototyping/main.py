

#check if status is ok 
from playwright.sync_api import sync_playwright
import time



def is_active(url: str) -> dict:
    #hold values for url 
    result = {
        "input_url": url,
        "final_url": None,
        "status_code": None,
        "title": "",
        "response_time_ms": 0,
        "error": None,
    }

    #context manager 
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)  #keep headless for speed
        page = browser.new_page()

        try:
            start = time.time()
            #add a timeout and wait for domcontentloaded so title vailible 
            response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
            result["response_time_ms"] = int((time.time() - start) * 1000)

            #if status code 200 
            if response:
                result["status_code"] = response.status
                result["final_url"] = page.url
                result["title"] = page.title()
            else:
                #navigation failed silently
                result["error"] = "No response from page.goto()"
                result["final_url"] = url

        except Exception as e:
            result["error"] = f"Navigation error: {e}"
            result["final_url"] = url

        browser.close()  #context manager closes playwright driver 

    return result



def main():
    urls = ["https://example.com", "https://www.python.org", "https://www.rpminc.com/",]


    for u in urls:
        response = is_active(u)
        print(response)
        print(response.keys())


if __name__ == "__main__":
    main()
