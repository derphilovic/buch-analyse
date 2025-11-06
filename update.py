import json
import requests
import time
from typing import Dict, Any

# Google Books API Konfiguration
API_KEY = "AIzaSyBSVQB4o_yTde-UhVUMRQjcuosAIbLiO6Y"  # Hier Ihren Google Books API Key eintragen
BASE_URL = "https://www.googleapis.com/books/v1/volumes"

def load_existing_books() -> list:
    """Lädt die existierenden Bücher aus der JSON-Datei."""
    with open('data.json', 'r', encoding='utf-8') as f:
        return json.load(f)['items']

def search_google_books(title: str, author: str) -> Dict[str, Any]:
    """Sucht ein Buch in der Google Books API."""
    query = f"intitle:{title}"
    if author:
        query += f"+inauthor:{author}"
    
    params = {
        'q': query,
        'key': API_KEY,
        'maxResults': 1
    }
    
    try:
        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        if 'items' in data and len(data['items']) > 0:
            return data['items'][0]
    except requests.exceptions.RequestException as e:
        print(f"Fehler bei der API-Anfrage: {e}")
    
    return None

def update_book_info(book: Dict[str, Any], google_data: Dict[str, Any]) -> Dict[str, Any]:
    """Aktualisiert die Buchinformationen mit Google Books Daten."""
    if not google_data or 'volumeInfo' not in google_data:
        return book
    
    volume_info = google_data['volumeInfo']
    
    # Aktualisiere nur leere Felder
    if not book['volumeInfo']['publishedDate']:
        book['volumeInfo']['publishedDate'] = volume_info.get('publishedDate', '')
    
    if not book['volumeInfo']['description']:
        book['volumeInfo']['description'] = volume_info.get('description', '')
    
    if not book['volumeInfo']['publisher']:
        book['volumeInfo']['publisher'] = volume_info.get('publisher', '')
    
    if not book['volumeInfo']['pageCount']:
        book['volumeInfo']['pageCount'] = volume_info.get('pageCount', '')
    
    if 'industryIdentifiers' in volume_info:
        for identifier in volume_info['industryIdentifiers']:
            if identifier['type'] in ['ISBN_10', 'ISBN_13']:
                book['volumeInfo']['industryIdentifiers'][0]['identifier'] = identifier['identifier']
                break
    
    if 'categories' in volume_info and not book['volumeInfo']['categories'][0]:
        book['volumeInfo']['categories'] = volume_info.get('categories', [''])
    
    return book

def main():
    """Hauptfunktion zum Aktualisieren der Bücher."""
    books = load_existing_books()
    updated_books = []
    
    for i, book in enumerate(books):
        print(f"Verarbeite Buch {i+1} von {len(books)}: {book['volumeInfo']['title']}")
        
        google_data = search_google_books(
            book['volumeInfo']['title'],
            book['volumeInfo']['authors'][0] if book['volumeInfo']['authors'] else ''
        )
        
        updated_book = update_book_info(book, google_data)
        updated_books.append(updated_book)
        
        # Warte kurz zwischen den API-Anfragen
        time.sleep(1)
    
    # Speichere aktualisierte Daten
    with open('data_updated.json', 'w', encoding='utf-8') as f:
        json.dump({"items": updated_books}, f, ensure_ascii=False, indent=2)
    
    print("Aktualisierung abgeschlossen. Daten wurden in 'data_updated.json' gespeichert.")

if __name__ == "__main__":
    main()