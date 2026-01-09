import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = 'https://accounts.ecitizen.go.ke/en/agencies'
headers = {
    'User-Agent': 'Mozilla/5.0 (compatible; MyAgencyCrawler/1.0)'
}

response = requests.get(BASE_URL, headers=headers)
soup = BeautifulSoup(response.text, 'html.parser')

agency_blocks = soup.find_all('a', class_='block overflow-hidden rounded-lg group bg-white hover:bg-gray-50 border border-gray-200')
print(agency_blocks)
agencies = []

for block in agency_blocks:
    name = block.find('h4').get_text(strip=True) if block.find('h4') else ''
    description = block.find('p').get_text(strip=True) if block.find('p') else ''
    logo_tag = block.find('img')
    logo_url = urljoin(BASE_URL, logo_tag['src']) if logo_tag and logo_tag.has_attr('src') else ''
    link = block['href'] if block.has_attr('href') else ''

    agencies.append({
        'name': name,
        'description': description,
        'logo': logo_url,
        'link': link
    })

# Output
for agency in agencies:
    print(f"{agency['name']} - {agency['link']}")
    print(f"Logo: {agency['logo']}")
    print(f"Desc: {agency['description'][:120]}...\n")
