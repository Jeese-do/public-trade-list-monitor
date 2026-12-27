"""Collect two public trade enforcement datasets. Never publish a partial pair."""
import base64
import csv
import hashlib
import io
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError

DHS = "https://www.dhs.gov/uflpa-entity-list"
CBP = "https://www.cbp.gov/document/stats/withhold-release-orders-findings"


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "PublicTradeListMonitor/1.0",
                                       "Cache-Control": "no-cache"}), timeout=40) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Unexpected response")
        data = response.read(750001)
        if not 1000 < len(data) <= 750000:
            raise ValueError("Unexpected size")
        if response.headers.get("Content-Length") and int(response.headers["Content-Length"]) != len(data):
            raise ValueError("Incomplete download")
        return data


def extract(dhs, page, retrieve):
    raw = dhs.decode("utf-8-sig")
    if not raw.rstrip().endswith("</html>") or DHS not in raw or "UFLPA Entity List" not in raw:
        raise ValueError("Missing DHS document metadata")
    sections = re.findall(r'(<p\b[^>]*>(?:(?!</p>).)*?Section 2\(d\)\(2\)\(B\)\([iv]+\)(?:(?!</p>).)*?</p>\s*<table\b.*?</table>)', raw, re.S | re.I)
    if len(sections) != 3 or len(re.findall(r'<table\b', raw, re.I)) != 3:
        raise ValueError("Unexpected DHS tables")
    clean = ('<html><link rel="canonical" href="'+DHS+'"><h1>UFLPA Entity List</h1>' + ''.join(sections) + '</html>').encode()
    if b'<script' in clean.lower() or clean.count(b'<tr') < 200:
        raise ValueError("Unexpected markup")
    links = {urljoin(CBP, path) for path in re.findall(r'href=["\x27]([^"\x27]+)["\x27]',page.decode('utf8'))
             if 'withhold-release-orders' in path.lower() and path.lower().endswith('.csv')}
    if len(links) != 1:
        raise ValueError("Expected one CSV")
    url = links.pop()
    if not re.fullmatch(r'https://www[.]cbp[.]gov/sites/default/files/[A-Za-z0-9_./-]+[.]csv',url) or '..' in url:
        raise ValueError("Unexpected link")
    data = retrieve(url)
    rows = list(csv.reader(io.StringIO(data.decode("cp1252"),newline=""),strict=True))
    if not data.startswith(b"Effective Date,Calendar Year,") or len(rows)<70 or any(len(row)!=11 for row in rows):
        raise ValueError("Unexpected CSV")
    return clean, data, url


def main():
    inputs = []
    for url in (DHS,CBP):
        try:
            inputs.append(fetch(url))
            print(url, len(inputs[-1]))
        except HTTPError as exc:
            print(url, exc.code)
    if len(inputs)!=2:
        raise SystemExit("Sources unavailable")
    clean,data,url=extract(*inputs,fetch)
    snapshot = {"time": int(time.time()), "source": [DHS,url]}
    for key,value in (("dhs",clean),("cbp",data)):
        snapshot[key]=base64.b64encode(value).decode()
        snapshot[key+"_sha256"]=hashlib.sha256(value).hexdigest()
    Path("snapshot.json").write_text(json.dumps(snapshot,indent=2)+"\n",encoding="ascii")


if __name__ == "__main__":
    main()
