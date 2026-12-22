"""Check public links in the published mental health article."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess

class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()
        self.active = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('class') == 'prose':
            self.active = True
        url = attrs.get('href', '')
        if self.active and tag == 'a' and url.startswith('https://'):
            self.urls.add(url)

    def handle_endtag(self, tag):
        if tag == 'main':
            self.active = False

article = Article()
article.feed(Path('docs/mental-health-resources.html').read_text(encoding='utf-8'))
failed = []
for url in sorted(article.urls):
    result = subprocess.run(['curl', '--silent', '--show-error', '--location',
        '--proto', '=https', '--max-time', '20', '--retry', '1', '--retry-max-time', '25',
        '--output', '/dev/null', '--write-out', '%{http_code} %{url_effective}', url],
        text=True, capture_output=True)
    print(url, result.stdout, result.stderr, flush=True)
    if result.returncode or not result.stdout.startswith('2'):
        failed.append(url)
if failed or not article.urls:
    raise SystemExit('Review manually (sites may block automated checks): ' + str(failed))
