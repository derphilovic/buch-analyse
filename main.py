import csv
import json

# Liste für alle Bücher
books = []

# CSV einlesen
with open('file.csv', mode='r', encoding='cp1252') as file:
    reader = csv.reader(file, delimiter=';')
    # Überspringe die Kopfzeile, da die erste Spalte die ID ist
    next(reader)
    
    for row in reader:
        # Google Books Format erstellen
        book = {
            "id": row[0],  # Erste Spalte enthält die ID
            "volumeInfo": {
                "title": row[3] if row[3] else "",  # Titel ist in der vierten Spalte
                "authors": [row[2]] if row[2] else [],  # Autor ist in der dritten Spalte
                "publishedDate": "",
                "description": "",
                "industryIdentifiers": [
                    {
                        "type": "ISBN",
                        "identifier": ""
                    }
                ],
                "publisher": "",
                "publishingLocation": "",
                "pageCount": "",
                "categories": [""],
                "shelf": row[11] if row[11] else "",  # Regal (Buc)
                "shelfNumber": row[13] if row[13] else "",  # Nummer
                "series": "",
                "volume": "",
                "mediaType": "",
                "keywords": [],
                "notes": ""
            }
        }
        books.append(book)

# In JSON-Datei schreiben
with open('data.json', 'w', encoding='utf-8') as f:
    json.dump({"items": books}, f, ensure_ascii=False, indent=2)