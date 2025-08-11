import sqlite3
import requests
import logging

# TOKEN = 'y0_AgAAAAATkWTWAAu00gAAAAEEgPnVAABbd0gGV85Ow7hCUGysaFqBSQK_5Q'
USERID_URL = 'https://api.webmaster.yandex.net/v4/user'
RECRAWL_URL_TEMPLATE = 'https://api.webmaster.yandex.net/v4/user/{}/hosts/{}/recrawl/queue'
# HOST = 'https:autosnab16.ru:443'

# Set up logging
logging.basicConfig(filename='app.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

def send_urls_to_yandex_for_recrawl():

    conn = sqlite3.connect('index.db')
    cursor = conn.cursor()
    cursor.execute("SELECT site_url, client_secret FROM sites")
    sites = cursor.fetchall()
    for site, token in sites:
        HOST = f'https:{site}:443'
        TOKEN = token
        # cursor.execute("SELECT url FROM index_urls WHERE yandex_check = 'yes' AND yandex_status != 'Success' AND site_url = ? LIMIT 2", (site,))
        cursor.execute(
            "SELECT url FROM index_urls WHERE yandex_check = 'yes' AND (yandex_status IS NULL OR yandex_status != 'Success') AND site_url = ? LIMIT 30",
            (site,))
        urls_to_recrawl = [row[0] for row in cursor.fetchall()]
        user_id = requests.get(USERID_URL, headers={'Authorization': f'OAuth {TOKEN}'}).json()['user_id']
        sent_urls_for_recrawl_set = set()
        for url in urls_to_recrawl:
            yandex_webmaster_recrawl_url = RECRAWL_URL_TEMPLATE.format(user_id, HOST)
            url_for_recrawl = {'url': f'{url}'}
            try:
                r = requests.post(yandex_webmaster_recrawl_url, headers={'Authorization': f'OAuth {TOKEN}'}, json=url_for_recrawl)
                if r.status_code == 429:
                    error_json = r.json()
                    logging.error(f"Error 429: {error_json['error_message']}")
                    logging.error(f"Daily quota: {error_json['daily_quota']}")
                    logging.error(f"Exceeded until: {error_json['exceeded_until']}")
                    logging.error(f"Error code: {error_json['error_code']}")
                r.raise_for_status()  # Raise an exception for bad status codes
                logging.info(f'Sent for recrawl: {url}')
                logging.info(f'Request: {r.request.method} {r.request.url} {r.request.headers}')
                logging.info(f'Response: {r.status_code} {r.reason} {r.text}')
                sent_urls_for_recrawl_set.add(url)
                sent_urls_set_len = len(sent_urls_for_recrawl_set)
                print('На переобход отправлено:', url)
                cursor.execute("UPDATE index_urls SET yandex_status = 'Success' WHERE url = ?", (url,))
                conn.commit()
            except requests.exceptions.RequestException as e:
                logging.error(f'Error sending for recrawl: {url} - {e}')
    conn.close()

if __name__ == "__main__":
    send_urls_to_yandex_for_recrawl()