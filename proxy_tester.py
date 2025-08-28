import requests
import concurrent.futures
import os
import threading
import sys

URLS = {
    "http":  "https://raw.githubusercontent.com/vmheaven/VMHeaven-Free-Proxy-Updated/refs/heads/main/http.txt",
    "https": "https://raw.githubusercontent.com/vmheaven/VMHeaven-Free-Proxy-Updated/refs/heads/main/https.txt",
    "socks4":"https://raw.githubusercontent.com/vmheaven/VMHeaven-Free-Proxy-Updated/refs/heads/main/socks4.txt",
    "socks5":"https://raw.githubusercontent.com/vmheaven/VMHeaven-Free-Proxy-Updated/refs/heads/main/socks5.txt",
}

OUTPUT_DIR = "proxies"
os.makedirs(OUTPUT_DIR, exist_ok=True)
WORKING_DIR = "working_proxies"
os.makedirs(WORKING_DIR, exist_ok=True)

TEST_URL = "http://httpbin.org/ip"
TIMEOUT = 10
MAX_WORKERS = 1000

lock = threading.Lock()
counters = {ptype: {"tested": 0, "working": 0, "not": 0, "total": 0} for ptype in URLS.keys()}

PROXY_FILES = {ptype: os.path.join(OUTPUT_DIR, f"{ptype}.txt") for ptype in URLS.keys()}
WORKING_FILES = {ptype: os.path.join(WORKING_DIR, f"working_{ptype}.txt") for ptype in URLS.keys()}

for file in WORKING_FILES.values():
    if os.path.exists(file):
        os.remove(file)


def download_proxies(ptype, url):
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        proxies = [line.strip() for line in r.text.splitlines() if line.strip()]
        path = PROXY_FILES[ptype]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(proxies))
        print(f"[OK] {ptype} list downloaded ({len(proxies)} proxies)")
        return path
    except Exception as e:
        print(f"[FAIL] {ptype}: {e}")
        return None


def load_proxies(path, ptype):
    with open(path, "r", encoding="utf-8") as f:
        proxies = [(line.strip(), ptype) for line in f if line.strip()]
    counters[ptype]["total"] = len(proxies)
    return proxies


def test_proxy(proxy_tuple):
    proxy, ptype = proxy_tuple
    try:
        if ptype in ["http", "https"]:
            proxy_dict = {"http": f"http://{proxy}", "https": f"http://{proxy}"}
        elif ptype == "socks4":
            proxy_dict = {"http": f"socks4://{proxy}", "https": f"socks4://{proxy}"}
        elif ptype == "socks5":
            proxy_dict = {"http": f"socks5://{proxy}", "https": f"socks5://{proxy}"}

        resp = requests.get(TEST_URL, proxies=proxy_dict, timeout=TIMEOUT)
        with lock:
            counters[ptype]["tested"] += 1
            if resp.status_code == 200:
                counters[ptype]["working"] += 1
                with open(WORKING_FILES[ptype], "a", encoding="utf-8") as f:
                    f.write(proxy + "\n")
            else:
                counters[ptype]["not"] += 1
    except:
        with lock:
            counters[ptype]["tested"] += 1
            counters[ptype]["not"] += 1
    print_status()


def print_status():
    with lock:
        sys.stdout.write("\033[2J\033[H") 
        for ptype, data in counters.items():
            print(
                f"{ptype}: total={data['total']} | tested={data['tested']} | "
                f"working={data['working']} | not={data['not']}"
            )


def test_type_proxies(ptype):
    path = PROXY_FILES[ptype]
    if os.path.exists(path):
        proxies = load_proxies(path, ptype)
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            executor.map(test_proxy, proxies)


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(URLS)) as executor:
        futures = [executor.submit(download_proxies, ptype, url) for ptype, url in URLS.items()]
        concurrent.futures.wait(futures)

    print("\n[INFO] Starting proxy tests...\n")

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(URLS)) as executor:
        futures = [executor.submit(test_type_proxies, ptype) for ptype in URLS.keys()]
        concurrent.futures.wait(futures)

    print("\n[INFO] Done. Working proxies saved per type in the 'working_proxies' folder.")

if __name__ == "__main__":
    main()
