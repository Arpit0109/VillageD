import urllib.request
import os
import sys

wheels = [
    ("xgboost", "https://files.pythonhosted.org/packages/2f/3c/925394671f6a1668e2a71886de66e80be694eaf37f615cec74eefaf43107/xgboost-3.4.1-py3-none-win_amd64.whl"),
    ("ortools", "https://files.pythonhosted.org/packages/fa/a0/0ff5b8e96bf165e6d6d8a4369a08e1697223b2465e94df403566133efb4e/ortools-9.15.6755-cp313-cp313-win_amd64.whl"),
    ("shap", "https://files.pythonhosted.org/packages/5e/55/79c09a897935df6f15e8b4e2f5f403e1ef6a7eb8c2ff9b17df4ebecf4ec7/shap-0.54.1-cp312-abi3-win_amd64.whl"),
    ("psycopg2_binary", "https://files.pythonhosted.org/packages/02/76/78229b43ea83f08b3ba9ebaa2323e1ba28c89c560ee1f4d9b23b3f9b2d87/psycopg2_binary-2.9.13-cp313-cp313-win_amd64.whl")
]

os.makedirs("wheel_cache", exist_ok=True)

for name, url in wheels:
    filename = os.path.join("wheel_cache", url.split("/")[-1])
    if os.path.exists(filename) and os.path.getsize(filename) > 100000:
        print(f"[SKIP] {name} already downloaded: {filename}")
        continue
    print(f"[DOWNLOADING] {name} from {url}...")
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as resp, open(filename, "wb") as out_file:
            total_size = int(resp.headers.get('Content-Length', 0))
            downloaded = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out_file.write(chunk)
                downloaded += len(chunk)
                if total_size > 0 and downloaded % (1024 * 1024 * 5) < 65536:
                    print(f"  {name}: {downloaded / (1024 * 1024):.1f} MB / {total_size / (1024 * 1024):.1f} MB")
        print(f"[SUCCESS] Downloaded {name} -> {filename}")
    except Exception as e:
        print(f"[ERROR] Failed to download {name}: {e}")
