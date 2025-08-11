from oauth2client.service_account import ServiceAccountCredentials
import httplib2
import json
from datetime import datetime
import xml.etree.ElementTree as ET
import os
import requests

# https://developers.google.com/search/apis/indexing-api/v3/prereqs#header_2
JSON_KEY_FILE = "auth.json"
SCOPES = ["https://www.googleapis.com/auth/indexing"]

credentials = ServiceAccountCredentials.from_json_keyfile_name(JSON_KEY_FILE, scopes=SCOPES)
http = credentials.authorize(httplib2.Http())

def indexURL(urls, http):
    ENDPOINT = "https://indexing.googleapis.com/v3/urlNotifications:publish"
    results = []

    for i, u in enumerate(urls, start=1):
        print(f"Отправка ссылки {i}/{len(urls)}: {u}")

        content = {}
        content['url'] = u.strip()
        content['type'] = "URL_UPDATED"
        json_ctn = json.dumps(content)

        response, content = http.request(ENDPOINT, method="POST", body=json_ctn)

        result = json.loads(content.decode())

        if "error" in result:
            error_message = "Error({} - {}): {}".format(result["error"]["code"], result["error"]["status"], result["error"]["message"])
            results.append((u, error_message))
        else:
            results.append((u, "Success"))

    return results

def read_urls_from_txt(filename):
    with open(filename, "r") as f:
        urls = f.read().splitlines()
    return urls

# def read_urls_from_xml(filename):
#     urls = []
#     tree = ET.parse(filename)
#     root = tree.getroot()
#
#     for url in root.iter('url'):
#         loc = url.find('loc')
#         if loc is not None:
#             urls.append(loc.text)
#
#     return urls

def read_urls_from_xml(filename):
    urls = []
    tree = ET.parse(filename)
    root = tree.getroot()

    # Detect namespace dynamically
    namespace = root.tag.split('}')[0][1:]

    for url in root.findall(f'{{{namespace}}}url'):
        loc = url.find(f'{{{namespace}}}loc')
        if loc is not None:
            urls.append(loc.text)

    return urls


def read_config(filename):
    config = {}
    with open(filename, "r") as f:
        for line in f:
            key, value = line.strip().split("=", 1)
            config[key] = value.strip()
    return config

def download_file(url, filename):
    response = requests.get(url)
    with open(filename, "wb") as f:
        f.write(response.content)

# Читаем конфигурацию из файла config.txt
config = read_config("config.txt")

# Если указан параметр index_link_file_xml, скачиваем файл и используем его
if "index_link_file_xml" in config:
    index_file = "downloaded_index.xml"
    download_file(config["index_link_file_xml"], index_file)
    urls = read_urls_from_xml(index_file)

# Если указан параметр index_txt, используем его в качестве имени файла с ссылками
elif "index_txt" in config:
    urls = read_urls_from_txt(config["index_txt"])

# Если ни один из параметров не указан, проверяем наличие links.txt или index.xml в текущей папке
else:
    current_dir = os.getcwd()
    txt_file = os.path.join(current_dir, "links.txt")
    xml_file = os.path.join(current_dir, "index.xml")

    if os.path.isfile(txt_file):
        urls = read_urls_from_txt(txt_file)
    elif os.path.isfile(xml_file):
        urls = read_urls_from_xml(xml_file)
    else:
        print("Не найден ни один из файлов: links.txt или index.xml")
        exit()

# Ограничиваем количество ссылок для индексации, если указан параметр limit_index_url
if "limit_index_url" in config:
    try:
        limit = int(config["limit_index_url"])
        urls = urls[:limit]
    except ValueError:
        print(f"Ошибка: значение параметра limit_index_url должно быть целым числом, получено: {config['limit_index_url']}")

# Индексируем ссылки
results = indexURL(urls, http)

# Записываем результаты в файл с отметкой даты и времени
now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
filename = f"result_{now}.txt"

with open(filename, "w") as f:
    for url, status in results:
        f.write(f"{url}: {status}\n")

print(f"Результаты индексации записаны в файл: {filename}")