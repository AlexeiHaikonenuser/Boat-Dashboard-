# Boat Dashboard

[English](README.md) | [Suomi](README.fi.md) | [Svenska](README.sv.md) | [Русский](README.ru.md) | **Deutsch**

[![Version 1.1.0](https://img.shields.io/badge/version-1.1.0-blue)](../CHANGELOG.md)

Eine kleine Web-App, die das Logbuch eines Bootes an einem Ort sammelt: Törns und ein öffentliches Journal, Motorstunden, Wartung, Ausgaben, Dokumente, Sensoren, Zeichnungen mit Notizen und mehr als ein Boot, wenn Sie das brauchen.

Die App ist mit Flask gebaut und nutzt SQLite. Ein eigener Datenbankserver ist nicht nötig. Jedes Boot hat eine eigene Datenbankdatei und lässt sich deshalb einzeln kopieren oder sichern.

**GitHub-Beschreibung (About):**  
Persönliches Bootslogbuch für Törns, Motorstunden, Wartung, Ausgaben, Dokumente und Sensoren. Ein Befehl erzeugt eine lauffähige Installation. SQLite, keine externe Datenbank.

## Was die App kann

- Anmeldung mit Benutzername und Passwort. Vor der Anmeldeseite kann ein Sicherheitscode verlangt werden, und ein Administrator kann diesen Schritt abschalten.
- Mehr als ein Boot führen und festlegen, wer welches Boot öffnen darf.
- Ein Törnjournal schreiben, einen Beitrag teilen und öffentliche Kommentare freigeben oder löschen, bevor sie sichtbar sind.
- Motorstunden, Wartungsintervalle, eine Checkliste an Bord und Passagiere festhalten.
- Ausgaben mit Belegfotos, Dokumente und Tipps speichern.
- Punkte auf Bootszeichnungen markieren (Rumpf, Motor, Mast und so weiter), mit Notizen und Fotos. Siehe [Zeichnungen](#zeichnungen).
- Temperatur, Luftfeuchte und Bilge anzeigen, die ein Sensor sendet.
- Die Oberfläche auf Englisch, Finnisch, Schwedisch, Russisch oder Deutsch umschalten.
- Fotos werden beim Hochladen verkleinert (längste Seite höchstens 1600 px), damit Handybilder die Festplatte nicht füllen.

## Voraussetzungen

- Python 3.10 oder neuer
- pip

Prüfen mit:

```bash
python3 --version
```

Unter Windows können Sie `py --version` oder `python --version` verwenden.

## Neue Installation

Diese Schritte legen ein leeres Dashboard mit einem Boot und einem Administratorkonto an.  
**Tun Sie das nicht, wenn Sie eine vorhandene Datenbank behalten wollen.** Nutzen Sie dann [Ein vorhandenes Boot übernehmen](#ein-vorhandenes-boot-übernehmen).

### 1. Dateien holen

```bash
git clone https://github.com/YOUR_USER/boat_dashboard.git
cd boat_dashboard
```

### 2. Virtuelle Umgebung anlegen und Pakete installieren

macOS und Linux:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Windows (Eingabeaufforderung):

```bat
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Die erste Datenbank anlegen

```bash
python fresh_start.py
```

Das Skript löscht eine vorhandene `main.db` und den Ordner `boats/` in diesem Verzeichnis und legt danach an:

| | |
|---|---|
| Sicherheitscode | `1234` |
| Benutzername | `admin` |
| Passwort | `admin123` |
| Boot | My First Boat, `admin` zugewiesen |

Ändern Sie das Passwort nach der ersten Anmeldung. Legen Sie unter **Secure Codes** einen eigenen Code an und löschen Sie danach `1234`.

### 4. Anmeldung auf dem eigenen Rechner erlauben

Die App ist für eine Website mit HTTPS eingerichtet. Unter `http://localhost` speichert der Browser das Anmelde-Cookie nicht, die Passwortseite lädt neu und Sie kommen nicht hinein.

Öffnen Sie `app.py` und ändern Sie nur für einen lokalen Test:

```python
app.config['SESSION_COOKIE_SECURE'] = True
```

in:

```python
app.config['SESSION_COOKIE_SECURE'] = False
```

Setzen Sie den Wert wieder auf `True`, wenn die Website über HTTPS läuft.

### 5. Starten

```bash
python app.py
```

Öffnen Sie [http://localhost:5000](http://localhost:5000).

## Täglicher Gebrauch

1. Geben Sie den Sicherheitscode ein, wenn dieser Schritt eingeschaltet ist.
2. Melden Sie sich an.
3. Wählen Sie ein Boot. Die Startseite zeigt Motorstunden, Sensoren und die Bootgalerie.
4. Das Seitenmenü führt zu Journal, Motorhistorie, Wartung, Zeichnungen, Checkliste, Passagieren, Tipps, Ausgaben, Dokumenten und Bootsdaten.

**Öffentliches Journal.** In den Journaleinstellungen können Sie das Journal veröffentlichen. Besucher öffnen es unter:

```text
http://localhost:5000/<bootsname>/journal
```

Leerzeichen im Bootsnamen werden zu Bindestrichen, der Name wird klein geschrieben. Ein Boot namens `My First Boat` steht unter `/my-first-boat/journal`. Kommentare zu einem öffentlichen Beitrag bleiben verborgen, bis Sie den Beitrag angemeldet öffnen und **Approve** drücken.

**Sicherheitscode an oder aus.** Melden Sie sich als Administrator an, öffnen Sie das Benutzermenü und wählen Sie **Secure Codes**. Der Schalter oben schaltet den zusätzlichen Code ein oder aus. Ausschalten löscht die Codes nicht.

**Eine Person hinzufügen.** Administratoren können Benutzer anlegen und einem Boot zuweisen. Ein Benutzer sieht nur Boote, denen er zugewiesen ist.

**Sicherung.** Auf der Admin-Bootsseite können Sie eine Zip-Datei mit der Datenbank eines Boots und den hochgeladenen Dateien herunterladen. Bewahren Sie auch eine Kopie von `main.db` auf. Die Zip-Datei enthält keine Benutzerkonten.

## Ein vorhandenes Boot übernehmen

Die Bootsdaten liegen an drei Stellen. Für Boot-ID 2 sind das die Dateien:

| Kopieren | In den neuen Ordner | Inhalt |
|---|---|---|
| `main.db` | `main.db` | Benutzer, Passwörter, Sicherheitscodes, Bootsliste |
| `boats/boat_2.db` | `boats/boat_2.db` | Törns, Motorstunden, Ausgaben, Tipps |
| `static/uploads/boat_2/` | `static/uploads/boat_2/` | Fotos, Dokumente, Belege |
| `private_uploads/boat_2/blueprints/` | `private_uploads/boat_2/blueprints/` | Zeichnungen und Fotos zu den Punkten |

Benennen Sie `boat_2.db` nicht in `boat_1.db` um. Die Zahl ist die Boot-ID, und die Bildpfade in der Datenbank verwenden dieselbe Zahl.

Danach im neuen Ordner:

```bash
pip install -r requirements.txt
python migrate_db.py
python app.py
```

`migrate_db.py` ergänzt fehlende Tabellen und Spalten, einschließlich der Zeichnungen-Tabellen, und legt bei Bedarf den Ordner `private_uploads/` an. Es löscht keine Törns, Benutzer oder Boot-IDs. Beim ersten Lauf schreibt es auch `main.db.bak` und `boats/boat_2.db.bak`. Sie können auch `python migrate_blueprints.py` einzeln ausführen.

Führen Sie **nicht** `fresh_start.py` in einem Ordner aus, der bereits Ihre alte `main.db` enthält. Das Skript löscht die alten Datenbanken.

Melden Sie sich mit dem alten Benutzernamen, Passwort und Sicherheitscode an.

## Sensorwerte

Ein Gerät kann JSON an `POST /api/sensor` senden:

```json
{
  "boat_id": 2,
  "secret": "the-secret-set-for-this-boat",
  "temperature": 18.2,
  "humidity": 61,
  "bilge_level": 0
}
```

Das Geheimnis stellen Sie auf der Admin-Bootsseite ein. Ein falsches Geheimnis wird abgelehnt.

## Aufbau des Projekts

```text
boat_dashboard/
├── app.py                  # startet Flask
├── routes.py               # Seiten und Sensor-API
├── models.py               # SQLite-Schema und Upgrades
├── auth.py                 # Anmeldeprüfungen
├── config.py               # Pfade, geheimer Schlüssel, Upload-Grenzen
├── translations.py         # Englisch, Finnisch, Schwedisch, Russisch, Deutsch
├── utils.py                # Motorstunden und Fotoverkleinerung
├── blueprints.py           # Zeichnungen, Punkte und private Fotos
├── fresh_start.py          # leere Installation (löscht alte Daten)
├── migrate_db.py           # alte Datenbank aktualisieren, Daten behalten
├── migrate_blueprints.py   # nur die Zeichnungen-Tabellen anlegen
├── templates/              # Seiten
├── static/                 # Symbole und zur Laufzeit öffentliche Uploads
├── private_uploads/        # Zeichnungsdateien (nicht in Git)
├── boats/                  # boat_1.db, boat_2.db, … (nicht in Git)
└── main.db                 # Benutzer und Bootsliste (nicht in Git)
```

## Konfiguration

`config.py` liest diese Einstellungen:

| Einstellung | Bedeutung |
|---|---|
| `SECRET_KEY` | Setzen Sie diese Umgebungsvariable auf einem Server. Lassen Sie den Standardschlüssel nicht auf einer öffentlichen Website. |
| `TIMEZONE` | Wird für „jetzt“ in Journalen verwendet. Standard `Europe/Helsinki`. |
| `ALLOWED_EXTENSIONS` | png, jpg, jpeg, gif, webp, pdf, gpx |
| `MAX_CONTENT_LENGTH` | 25 MB pro Upload, auch in `app.py` gesetzt |

Erzeugte Dateien stehen in `.gitignore`: `*.db`, `boats/`, `static/uploads/`, `private_uploads/` (außer `.gitkeep`), `logs/` und virtuelle Umgebungen. Nehmen Sie sie nicht in Git auf. Sie enthalten Passwörter, private Törns und Fotos.

## Zeichnungen

Jedes Boot kann mehrere Zeichnungen haben — ein Seitenriss, ein Deckplan, ein Foto des Motors, ein Mastdiagramm oder ein anderes Bild. Öffnen Sie **Zeichnungen** im Seitenmenü.

- Laden Sie eine JPG-, PNG- oder WEBP-Datei hoch, oder eine PDF (die erste Seite wird verwendet). Geben Sie der Zeichnung einen Namen und wechseln Sie mit den Reitern über dem Bild zwischen den Zeichnungen.
- Umbenennen, ersetzen oder löschen Sie eine Zeichnung über das Menü neben den Reitern. Beim Ersetzen des Bildes bleiben die Punkte an denselben relativen Stellen.
- Klicken Sie (am Telefon: tippen Sie) auf die Zeichnung, um einen nummerierten Punkt zu setzen. Jeder Punkt hat einen Titel, eine Kategorie (Motor, Installation, Rigg, Elektrik oder Sonstiges), eine Notiz, ein Datum und so viele Fotos, wie Sie brauchen.
- Ziehen Sie eine Markierung, um sie zu verschieben. Die Positionen werden als Prozentanteil des Bildes gespeichert, damit sie auf einem kleinen und einem großen Bildschirm an Ort und Stelle bleiben.
- Die Liste neben der Zeichnung (am Telefon darunter) lässt sich nach Kategorie filtern. Ein Kamerasymbol zeigt, wie viele Fotos ein Punkt hat. Fotos öffnen sich in einer größeren Ansicht.

![Zeichnungen am Desktop, mit einer Segelbootzeichnung und nummerierten Punkten](../docs/screenshots/blueprints-desktop.png)

![Zeichnungen am Telefon, mit der Punktkarte unter der Zeichnung](../docs/screenshots/blueprints-phone.png)

Zeichnungsdateien liegen in `private_uploads/`, nicht in `static/`. Nur ein angemeldeter Benutzer, der diesem Boot zugeordnet ist, kann sie öffnen.

**PDF-Uploads** brauchen auf dem Server das Paket `poppler-utils` (Befehl `pdftoppm`). Es ist optional. Ohne das Paket speichern Sie die PDF-Seite als Bild und laden dieses hoch.

### Bestehende Installation auf 1.1.0 aktualisieren

1. Kopieren Sie die neuen Dateien in den App-Ordner (siehe Struktur oben). Sie brauchen insbesondere `blueprints.py`, `migrate_blueprints.py` und `templates/blueprints.html` sowie die Änderungen in `app.py`, `templates/base.html` und `translations.py`.
2. Führen Sie in diesem Ordner aus:

```bash
python migrate_blueprints.py
```

`migrate_db.py` legt ebenfalls die neuen Tabellen und den Ordner `private_uploads/` an. Keines der Skripte löscht vorhandene Daten, und beide dürfen mehrfach ausgeführt werden.

3. Starten Sie die App neu.

Neue Installationen mit `fresh_start.py` enthalten die Zeichnungen-Tabellen und den Ordner `private_uploads/` bereits.

## Betrieb

- Hinter HTTPS betreiben und `SESSION_COOKIE_SECURE = True` lassen.
- Administratorpasswort und Sicherheitscode ändern.
- Einen langen zufälligen `SECRET_KEY` setzen.
- `python app.py` nutzt den Entwicklungsserver von Flask (`debug=True`). Für eine öffentliche Website die App mit einem WSGI-Server wie gunicorn hinter nginx oder Caddy betreiben.
- Der Entwicklungsserver lauscht auf allen Schnittstellen, Port 5000.

## Lizenz

MIT
