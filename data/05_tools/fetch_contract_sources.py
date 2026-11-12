import re,urllib.request,urllib.parse
from pathlib import Path
DEST=Path(__file__).resolve().parents[1]/'02_players/contract_sources'
def main():
    DEST.mkdir(exist_ok=True)
    for year,code in [(2024,9985),(2025,11394),(2026,11861)]:
        url=f'https://www.koreabaseball.com/MediaNews/Notice/View.aspx?bdSe={code}'
        raw=urllib.request.urlopen(url,timeout=30).read();(DEST/f'kbo-{year}.html').write_bytes(raw)
        text=raw.decode('utf-8-sig')
        for link in re.findall(r'href=["\']([^"\']+)["\']',text):
            if 'FileDownload' in link and '.xlsx' in link:
                target=urllib.parse.urljoin(url,link.replace('&amp;','&'))
                data=urllib.request.urlopen(target,timeout=60).read();(DEST/f'kbo-{year}.xlsx').write_bytes(data);print(year,len(data),flush=True)
if __name__=='__main__':main()
