import sqlite3
import requests
from oauth2client.service_account import ServiceAccountCredentials
import httplib2
import json
import logging
import os
import time

# Google Indexing API settings
SCOPES = ["https://www.googleapis.com/auth/indexing"]
ENDPOINT = "https://indexing.googleapis.com/v3/urlNotifications:publish"

# Configure logging
logging.basicConfig(filename='app.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', datefmt='%Y-%m-%d %H:%M:%S')


# Database settings
DB_FILE = "index.db"
TABLE_NAME = "index_urls"
SITES_TABLE = "sites"

# Connect to database
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

try:
    # Iterate over all sites in the sites table
    # cursor.execute("SELECT site_name FROM " + SITES_TABLE)
    # sites = cursor.fetchall()

    cursor.execute("SELECT site_name, site_url FROM " + SITES_TABLE)
    sites = cursor.fetchall()

    for site in sites:
        site_name = site[0]
        site_url_name = site[1]
        auth_dir = os.path.join(os.path.dirname(__file__), site_name)
        JSON_KEY_FILE = os.path.join(auth_dir, "auth.json")

        try:
            # Authenticate with Google
            credentials = ServiceAccountCredentials.from_json_keyfile_name(JSON_KEY_FILE, scopes=SCOPES)
            http = credentials.authorize(httplib2.Http())

            # Retrieve URLs from database with limit
            # cursor.execute("SELECT url FROM " + TABLE_NAME + " WHERE google_check = 'yes' AND google_status IS NULL LIMIT 200")
            # cursor.execute(
            #     "SELECT url FROM " + TABLE_NAME + " WHERE google_check = 'yes' AND google_status IS NULL AND site_url LIKE '%site_url_name%' LIMIT 200")
            # cursor.execute(f"SELECT url FROM {TABLE_NAME}  LIMIT 200")
            # test_urls = [row[0] for row in cursor.fetchall()]
            #
            #
            # cursor.execute(f"SELECT site_url FROM {TABLE_NAME} WHERE  site_url LIKE '%site_url_name%' LIMIT 200")
            # test_urls = [row[0] for row in cursor.fetchall()]
            # print("Test query results:", test_urls)

            like_pattern = f"%{site_url_name}%"

            # Вывод значения переменной site_url_name для проверки
            print(f"Searching for site_url containing: {site_url_name}")

            # Подготовка запроса с параметризацией
            query = f"""
            SELECT url 
            FROM {TABLE_NAME} 
            WHERE google_check = 'yes' 
            AND google_status IS NULL 
            AND site_url LIKE ? COLLATE NOCASE 
            LIMIT 200
            """

            # Выполнение запроса с параметром
            cursor.execute(query, (like_pattern,))
            urls_to_index  = [row[0] for row in cursor.fetchall()]




            # Send URLs to Google for indexing
            results = []
            for url in urls_to_index:
                content = {}
                content['url'] = url.strip()
                content['type'] = "URL_UPDATED"
                json_ctn = json.dumps(content)
                response, content = http.request(ENDPOINT, method="POST", body=json_ctn)
                result = json.loads(content.decode())
                print('Added :' ,  url)

                if "error" in result:
                    error_message = "Error({} - {}): {}".format(result["error"]["code"], result["error"]["status"], result["error"]["message"])
                    # results.append((url, error_message))
                    logging.error(f"{url} -- {error_message}")
                else:
                    results.append((url, "Success"))
                    logging.info(f"Added : {url}")

                time.sleep(3)

            # Update database with results
            for url, status in results:
                cursor.execute("UPDATE " + TABLE_NAME + " SET google_status = ? WHERE url = ?", (status, url))
                conn.commit()

        except Exception as e:
            logging.error(f"Error processing site {site_name}: {str(e)}")

except sqlite3.Error as e:
    logging.error(f"Database error: {str(e)}")

finally:
    # Close database connection
    conn.close()