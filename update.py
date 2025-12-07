import json
import requests
import time
from typing import Dict, Any

# Google Books API Konfiguration
API_KEY = "AIzaSyBSVQB4o_yTde-UhVUMRQjcuosAIbLiO6Y"  # Hier Ihren Google Books API Key eintragen
BASE_URL = "https://www.googleapis.com/books/v1/volumes"

def load_existing_books() -> list:
    """Lädt die existierenden Bücher aus der JSON-Datei."""
    try:
        with open('data.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            items = data.get('items', []) if isinstance(data, dict) else []
            return items if isinstance(items, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []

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


def has_isbn(book: Dict[str, Any]) -> bool:
    """Prüft, ob das Buch bereits eine ISBN (ISBN_10 oder ISBN_13) hat."""
    if not isinstance(book, dict):
        return False

    volume = book.get('volumeInfo') or {}

    # Check common place: industryIdentifiers (list of dicts)
    ids = volume.get('industryIdentifiers') or []
    if isinstance(ids, list):
        for identifier in ids:
            if isinstance(identifier, dict):
                typ = (identifier.get('type') or '').upper()
                ident = identifier.get('identifier')
                if ident and ('ISBN' in typ):
                    return True
            elif isinstance(identifier, str) and identifier.strip():
                return True

    # Also accept other possible keys where ISBN-like data might be stored
    for key in ('ISBN_13', 'ISBN_10', 'isbn', 'isbn13', 'isbn10'):
        val = volume.get(key)
        if isinstance(val, str) and val.strip():
            return True
        if isinstance(val, list) and any(isinstance(x, str) and x.strip() for x in val):
            return True

    return False

def update_book_info(book: Dict[str, Any], google_data: Dict[str, Any]) -> Dict[str, Any]:
    """Aktualisiert die Buchinformationen mit Google Books Daten."""
    if not google_data or 'volumeInfo' not in google_data:
        return book

    volume_info = google_data.get('volumeInfo', {})

    # Ensure volumeInfo structure exists on the book
    existing = book.setdefault('volumeInfo', {})

    # Aktualisiere nur leere Felder (sicherer Zugriff)
    if not existing.get('publishedDate'):
        existing['publishedDate'] = volume_info.get('publishedDate', '')

    if not existing.get('description'):
        existing['description'] = volume_info.get('description', '')

    if not existing.get('publisher'):
        existing['publisher'] = volume_info.get('publisher', '')

    if not existing.get('pageCount'):
        existing['pageCount'] = volume_info.get('pageCount', '')

    # Industry identifiers (ISBN) - only set if not present
    existing_ids = existing.get('industryIdentifiers') or []
    def _id_has_isbn(id_):
        if not isinstance(id_, dict):
            return False
        typ = (id_.get('type') or '').upper()
        ident = id_.get('identifier')
        return bool(ident) and ('ISBN' in typ)

    has_existing_isbn = any(_id_has_isbn(id_) for id_ in existing_ids)

    if not has_existing_isbn:
        for identifier in volume_info.get('industryIdentifiers', []) or []:
            if isinstance(identifier, dict):
                typ = (identifier.get('type') or '').upper()
                ident = identifier.get('identifier')
                if ('ISBN' in typ) and ident:
                    # append or set as first identifier
                    if existing_ids:
                        existing_ids[0] = identifier
                    else:
                        existing_ids.append(identifier)
                    existing['industryIdentifiers'] = existing_ids
                    break

    # Kategorien - nur setzen, wenn aktuell leer oder keine sinnvollen Einträge
    if not existing.get('categories') or not any(existing.get('categories', [])):
        existing['categories'] = volume_info.get('categories', [''])

    return book

def main():
    """Hauptfunktion zum Aktualisieren der Bücher."""
    books = load_existing_books()
    updated_books = []
    
    for i, book in enumerate(books):
        title = book.get('volumeInfo', {}).get('title', '<unknown>')
        print(f"Verarbeite Buch {i+1} von {len(books)}: {title}")

        # Wenn das Buch bereits eine ISBN hat, überspringen und melden
        if has_isbn(book):
            print(f"Book {title} skipped")
            updated_books.append(book)
            continue

        authors = book.get('volumeInfo', {}).get('authors') or []
        author = authors[0] if authors else ''

        google_data = search_google_books(
            title,
            author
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