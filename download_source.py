"""Obtain BankCorp source CSVs from the documented upstream mirror for local study."""
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import shutil

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
BASE = "https://github.com/shuyaolou/Banking_data_analysis/raw/refs/heads/main/Data/"
FILES = ["customers", "branches", "accounts", "loans", "loan_payments", "cards", "card_transactions"]

def download(name):
    target = RAW / (name + ".csv")
    temp = target.with_suffix(".part")
    with urlopen(BASE + target.name, timeout=120) as response, temp.open("wb") as output:
        shutil.copyfileobj(response, output)
    with temp.open("rb") as f:
        if f.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
            temp.unlink()
            raise RuntimeError(f"{name}: upstream returned an LFS pointer; download from the source repository instead.")
    temp.replace(target)
    print(target.name, target.stat().st_size, "bytes")

if __name__ == "__main__":
    RAW.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, FILES))
