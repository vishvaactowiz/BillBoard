from lxml import html
import json
import mysql.connector
from datetime import datetime

def convert_to_mysql_date(date_str):
    try:
        return datetime.strptime(date_str, '%m/%d/%y').strftime('%Y-%m-%d')
    except ValueError:
        return None

mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="actowiz"
)

cursor = mydb.cursor()

cursor.execute("CREATE DATABASE IF NOT EXISTS billboard_data")
cursor.execute("USE billboard_data")

cursor.execute("""
CREATE TABLE IF NOT EXISTS songs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    song_name VARCHAR(255),
    artist VARCHAR(255),
    debut_position VARCHAR(50),
    debut_date DATE,
    peak_position VARCHAR(50),
    peak_date DATE,
    img_url VARCHAR(255),
    award_list TEXT,
    meta JSON
)
""")


with open('new_billboard.html', 'r', encoding='utf-8') as f:
    data = f.read()

tree = html.fromstring(data)


all_data = tree.xpath("//div[@id='post-1479786']//div[@class='o-chart-results-list-row-container']//ul//li[contains(@class,'a-chart-result-item-container')]")

song = []
debut_positions = [
    x.strip()
    for x in tree.xpath("//div[@class='o-chart-position-stats__debut']//span/text()")
    if x.strip()
]
peak_positions = [
    x.strip()
    for x in tree.xpath("//div[@class='o-chart-position-stats__peak']//span/text()")
    if x.strip()
]
all_dates = [
    x.strip()
    for x in tree.xpath("//div[@class='o-chart-position-stats__date']//span/a/text()")
    if x.strip()
]
awards = [
    a.strip()
    for a in tree.xpath(".//div[contains(@class,'o-chart-awards')]//p/text()")
    if a.strip()
]

peak_date = all_dates[1::2]
debut_dates = all_dates[0::2]

for idx, s in enumerate(all_data):

    song_data = {
        'song_name': s.xpath("string(.//h3[@id='title-of-a-story']/text())").strip(),
        'artist': s.xpath("string(.//span[contains(@class,'c-label')]/a/text())").strip() if s.xpath("string(.//span[contains(@class,'c-label')]/a/text())").strip() else s.xpath("string(.//span[contains(@class,'c-label')]/text())").strip(),
        'meta': {
            i.xpath("string(.//span/text())").strip(): i.xpath("string(./li/span/text())").strip()
            for i in s.xpath(".//div") if i.xpath("string(.//span/text())")
        },
        'img': s.xpath("string(./parent::ul/li//img/@src | ./parent::ul/li//img/@data-src)").strip(),
        'debut_position': debut_positions[idx] if idx < len(debut_positions) else "",
        'debut_date': convert_to_mysql_date(debut_dates[idx]) if idx < len(debut_dates) else None,  
        'peak_position': peak_positions[idx] if idx < len(peak_positions) else "",
        'peak_date': convert_to_mysql_date(peak_date[idx]) if idx < len(peak_date) else None, 
        'award_list': awards[idx] if idx < len(awards) else "",
    }

    cursor.execute("""
    INSERT INTO songs (song_name, artist, debut_position, debut_date, peak_position, peak_date, img_url, award_list, meta)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        song_data['song_name'],
        song_data['artist'],
        song_data['debut_position'],
        song_data['debut_date'], 
        song_data['peak_position'],
        song_data['peak_date'],  
        song_data['img'],
        song_data['award_list'],
        json.dumps(song_data['meta'], ensure_ascii=False)  # Store meta as JSON
    ))

mydb.commit()

with open('output.json', 'w', encoding='utf-8') as f:
    json.dump(song, f, indent=4, default=str)

cursor.close()
mydb.close()