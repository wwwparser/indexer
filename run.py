from flask import Flask, render_template, request, redirect, url_for, flash
# from flask import Flask, render_template, request, flash
from flask import send_file
import sqlite3
import xlsxwriter
import xml.etree.ElementTree as ET
import logging
from flask_httpauth import HTTPBasicAuth
import os


auth = HTTPBasicAuth()


logging.basicConfig(filename='app.log', level=logging.DEBUG, format='%(asctime)s %(levelname)s: %(message)s', datefmt='%Y-%m-%d %H:%M:%S')


app = Flask(__name__)
app.secret_key = 'sUp3r_S3cr3t_K3y_H3r3'



# Create the database and tables if they don't exist
conn = sqlite3.connect('index.db')
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS sites (
        site_url TEXT PRIMARY KEY,
        site_name TEXT,
        json_file TEXT,
        import_url TEXT,
        client_id TEXT,
        client_secret TEXT,
        redirect_uri TEXT
    );
''')
cursor.execute('''
    CREATE TABLE IF NOT EXISTS index_urls (
        url TEXT,
        site_url TEXT,
        yandex_check TEXT,
        google_check TEXT,
        yandex_status TEXT,
        google_status TEXT,
        date TEXT,
        server_reply TEXT,
        FOREIGN KEY (site_url) REFERENCES sites (site_url)
    );
''')
conn.commit()
conn.close()

@auth.verify_password
def verify_password(username, password):
    # Your authentication logic here
    # Return True if the password is correct, False otherwise
    return username == 'admin' and password == '108108'


# Define the routes
@app.route('/')
@auth.login_required
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if verify_password(username, password):
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'error')
    return render_template('login.html')


@app.route('/add_site', methods=['GET', 'POST'])
@auth.login_required
def add_site():
    if request.method == 'POST':
        try:
            site_name = request.form['site_name']
            site_url = request.form['site_url']
            json_file = request.files['json_file']
            import_url = request.files['import_url']
            client_id = request.form['client_id']
            client_secret = request.form['token']
            redirect_uri = request.form['redirect_uri']
            yandex_check = request.form.get('yandex_check', False)
            google_check = request.form.get('google_check', False)

            # Create a directory with the site name if it doesn't exist
            site_dir = os.path.join(os.path.dirname(__file__), site_name)
            if not os.path.exists(site_dir):
                os.makedirs(site_dir)

            # Save the uploaded files in the site directory
            json_file.save(os.path.join(site_dir, 'auth.json'))
            import_url.save(os.path.join(site_dir, import_url.filename))

            # # Save the uploaded files in the site directory
            # json_file.save(os.path.join(site_dir, json_file.filename))
            # import_url.save(os.path.join(site_dir, import_url.filename))

            conn = sqlite3.connect('index.db')
            cursor = conn.cursor()
            cursor.execute("INSERT INTO sites (site_url, site_name, json_file, import_url, client_id, client_secret, redirect_uri) VALUES (?, ?, ?, ?, ?, ?, ?)", (site_url, site_name, json_file.filename, import_url.filename, client_id, client_secret, redirect_uri))
            conn.commit()
            conn.close()

            # json_file.save(json_file.filename)
            # import_url.save(import_url.filename)

            if import_url.filename.endswith('.xml'):
                urls = read_urls_from_xml(os.path.join(site_dir, import_url.filename))
            elif import_url.filename.endswith('.txt'):
                urls = read_urls_from_txt(os.path.join(site_dir, import_url.filename))
            else:
                flash('Invalid file format', 'error')
                return render_template('add_site.html')

            # if import_url.filename.endswith(('.xml', '.txt')):
            #     urls_xml = read_urls_from_xml(import_url)
            #     urls_txt = read_urls_from_txt(import_url)
            #     urls = urls_xml + urls_txt

            conn = sqlite3.connect('index.db')
            cursor = conn.cursor()
            for url in urls:
                yandex_status = 'yes' if yandex_check else 'no'
                google_status = 'yes' if google_check else 'no'
                cursor.execute("INSERT INTO index_urls (url, site_url, yandex_check, google_check) VALUES (?, ?, ?, ?)", (url, site_url, yandex_status, google_status))
            conn.commit()
            conn.close()

            process_data(site_url, json_file.filename, import_url.filename, yandex_check, google_check)

            flash('Site added successfully', 'success')
        except sqlite3.Error as e:
            flash(f'Database error: {e}', 'error')
        except Exception as e:
            flash(f'An error occurred: {e}', 'error')

    return render_template('add_site.html')

def process_data(site_url, json_file, import_url, yandex_check, google_check):
# Add your data processing logic here
    pass

def read_urls_from_txt(filename):
    with open(filename, "r") as f:
        urls = f.read().splitlines()
    return urls
def read_urls_from_xml(filename):
    tree = ET.parse(filename)
    root = tree.getroot()
    namespace = root.tag.split('}')[0][1:]
    urls = []
    for url in root.findall(f'{{{namespace}}}url'):
        loc = url.find(f'{{{namespace}}}loc')
        if loc is not None:
            urls.append(loc.text)
    return urls

@app.route('/report')
@auth.login_required
def report():
    conn = sqlite3.connect('index.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            s.site_name, 
            s.site_url, 
            COUNT(i.url) AS num_links
        FROM 
            sites s
        LEFT JOIN 
            index_urls i ON s.site_url = i.site_url
        GROUP BY 
            s.site_url
    """)
    sites = cursor.fetchall()
    conn.close()
    return render_template('report.html', sites=sites)

@app.route('/logs')
@auth.login_required
def logs():
    with open('app.log', 'r') as f:
        logs = f.readlines()[-1000:]
    return render_template('logs.html', logs=logs)



@app.route('/delete_site/<site_name>/<site_url>')
@auth.login_required
def delete_site(site_name, site_url):
    conn = sqlite3.connect('index.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sites WHERE site_name = ?", (site_name,))
    cursor.execute("DELETE FROM index_urls WHERE site_url = ?", (site_url,))
    conn.commit()
    conn.close()
    flash('Site deleted successfully', 'success')
    return redirect(url_for('report'))


@app.route('/generate_report/<site_url>')
def generate_report(site_url):
    conn = sqlite3.connect('index.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sites WHERE site_url = ?", (site_url,))
    site = cursor.fetchone()
    cursor.execute("SELECT * FROM index_urls WHERE site_url = ?", (site_url,))
    urls = cursor.fetchall()
    conn.close()

    # Create XLSX file
    workbook = xlsxwriter.Workbook('report.xlsx')
    worksheet = workbook.add_worksheet()
    worksheet.write('A1', 'Site Name')
    worksheet.write('B1', 'Site URL')
    worksheet.write('C1', 'URL')
    worksheet.write('D1', 'Yandex Check')
    worksheet.write('E1', 'Google Check')
    worksheet.write('F1', 'Yandex Status')
    worksheet.write('G1', 'Google Status')
    worksheet.write('H1', 'Date')
    worksheet.write('I1', 'Server Reply')

    worksheet.write('A2', site[1])
    worksheet.write('B2', site[0])

    for i, url in enumerate(urls):
        worksheet.write(i + 2, 2, url[0])
        worksheet.write(i + 2, 3, url[2])
        worksheet.write(i + 2, 4, url[3])
        worksheet.write(i + 2, 5, url[4])
        worksheet.write(i + 2, 6, url[5])
        worksheet.write(i + 2, 7, url[6])
        worksheet.write(i + 2, 8, url[7])

    workbook.close()

    return send_file('report.xlsx', as_attachment=True)


def read_urls_from_txt(filename):
    with open(filename, "r") as f:
        urls = f.read().splitlines()
    return urls

def read_urls_from_xml(filename):
    urls = []
    tree = ET.parse(filename)
    root = tree.getroot()
    namespace = root.tag.split('}')[0][1:]
    for url in root.findall(f'{{{namespace}}}url'):
        loc = url.find(f'{{{namespace}}}loc')
        if loc is not None:
            urls.append(loc.text)
    return urls



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
