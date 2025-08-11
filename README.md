## Проект: Индексация ссылок (Flask + скрипты Google/Yandex)

Код в этой папке не содержит секретных данных (без `auth.json`, без локальных БД и входных файлов).

### Что внутри
- `run.py` — веб‑панель (Flask) для загрузки ссылок по сайтам, просмотра логов и выгрузки отчётов.
- `templates/` — HTML‑шаблоны интерфейса.
- `google-index.py` — отправка URL в Google Indexing API.
- `yandex-index.py`, `yandex.py` — скрипты для Яндекса (рекроулинг/обработка).  
- `requirements.txt` — зависимости для веб‑панели.  
- `Dockerfile.flask`, `docker-compose.yml` — для контейнерного запуска.

Обратите внимание: файл `requirements.txt` покрывает Flask‑часть. Для `google-index.py` дополнительно нужны пакеты `requests`, `oauth2client`, `httplib2`.

### Требования
- Python 3.9+ (рекомендуется та же версия, что в Dockerfile)
- pip
- Для Docker‑запуска: Docker и Docker Compose

### Быстрый старт (локально)
1) Создайте окружение и установите зависимости:
```
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
# Для скрипта Google Indexing (только если будете его запускать):
pip install requests oauth2client httplib2
```

2) Запустите веб‑панель:
```
python run.py
```
Откройте `http://localhost:5000`. Веб‑панель при первом запуске автоматически создаст `index.db` и таблицы.

3) Вход в панель: логин `admin`, пароль `108108` (настоятельно рекомендуем изменить в `run.py`).

4) Добавление сайта: раздел «Add Site» (`/add_site`).
- Загрузите сервисный файл ключа Google (`auth.json`) — положится в папку с именем сайта.
- Загрузите входной файл ссылок: `sitemap.xml` или `.txt` со списком URL (по одному в строке).  
- После добавления ссылки попадут в таблицу `index_urls` для выбранного домена.

5) Отчёты и логи:
- Отчёт по сайтам: `/report` (кнопка выгрузки XLSX генерирует `report.xlsx`).
- Логи приложения: `/logs` (берутся из `app.log`).

### Индексация Google
1) Убедитесь, что для каждого сайта создана папка с названием сайта и в ней лежит `auth.json` сервисного аккаунта Google.  
2) Дайте сервисному аккаунту права в Search Console на соответствующий ресурс (владение/полные права).  
3) Пометьте нужные URL в БД: поле `google_check = 'yes'`, при этом `google_status IS NULL`.
4) Запустите:
```
python google-index.py
```
Скрипт возьмёт до 200 URL на сайт, отправит `URL_UPDATED` в Google Indexing API, сделает паузу 3 сек между запросами, логирует в `app.log` и проставляет `google_status = 'Success'` при успехе. Учитывайте квоты Indexing API.

### Индексация Яндекс
В комплекте есть скрипты `yandex-index.py` и `yandex.py`. Использование аналогичное: подготовьте список ссылок, отметьте нужные поля в БД, затем запустите скрипт. Подробности можно адаптировать под конкретные требования.

### Структура данных (SQLite `index.db`)
- Таблица `sites(site_url PRIMARY KEY, site_name, json_file, import_url, client_id, client_secret, redirect_uri)`
- Таблица `index_urls(url, site_url, yandex_check, google_check, yandex_status, google_status, date, server_reply)`

### Запуск в Docker
1) Перейдите в папку `dist` и проверьте `docker-compose.yml`. По умолчанию там volume привязан к `"/root/Indexer:/app"`. На Windows или другом окружении:
- Либо удалите раздел `volumes`,
- Либо замените на маппинг текущей папки: `./:/app`

Пример фрагмента:
```
services:
  flask_app:
    build:
      context: .
      dockerfile: Dockerfile.flask
    # volumes:
    #   - ./:/app
    ports:
      - "5000:5000"
    restart: always
    environment:
      - FLASK_APP=run.py
```

2) Соберите и запустите контейнер:
```
docker compose build --no-cache
docker compose up -d
# или старый синтаксис:
docker-compose build --no-cache
docker-compose up -d
```
Приложение будет доступно на `http://localhost:5000`.

### Безопасность и секреты
- Не коммитьте `auth.json`, `index.db`, входные `.xml`/`.txt` с приватными ссылками.
- Смените дефолтные учётные данные в `run.py` (логин/пароль) перед развёртыванием.
- Держите ключи сервисных аккаунтов только локально/в секретах CI/CD.

### Типичные вопросы
- Как связаны папки сайтов и `auth.json`?  
  При добавлении сайта создаётся папка с именем сайта, туда складываются `auth.json` и входной файл ссылок. Скрипт `google-index.py` ищет ключ именно по имени папки сайта.
- Почему нет зависимостей для Google в `requirements.txt`?  
  Flask‑часть отделена от индексации. Установите дополнительно: `pip install requests oauth2client httplib2`.

### Поддержка и доработки
Автор может адаптировать логику загрузки, формат отчётов, фильтрацию, интеграции и обработку квот под задачи заказчика.

Мой телеграм @yurimosoha



