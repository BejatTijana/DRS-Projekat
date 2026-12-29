
# Dnevnik prelazaka, komentari i popularne staze

## 1. Pregled implementacije

Ovaj dio projekta TRAG obuhvata:

- Evidentiranje prelazaka planinarskih staza.
- Pregled, izmjenu i brisanje sopstvenih prelazaka.
- Evidenciju najbržeg prelaska staze.
- Dodavanje komentara sa fotografijama.
- Slanje email obavještenja autorima staza.
- Rangiranje popularnih staza.
- Redis keširanje i invalidaciju podataka.

## 2. Dnevnik prelazaka

Planinari i autori mogu evidentirati prelazak bilo koje
planinarske staze.

Za svaki prelazak evidentiraju se:

- Datum prelaska.
- Trajanje prelaska u minutima.
- Pređena udaljenost u kilometrima.
- Vremenski uslovi.
- Opciona fotografija.

Podržani vremenski uslovi su sunčano, oblačno,
kiša, snijeg i magla.

### Model podataka

Model TrailCrossing predstavlja jedan prelazak staze.

Podaci se čuvaju u PostgreSQL tabeli trail_crossings.

Model sadrži identifikator prelaska, identifikator korisnika,
identifikator staze, datum, trajanje, udaljenost,
vremenske uslove, putanju fotografije i vrijeme kreiranja.

Veze sa korisnikom i stazom ostvarene su stranim ključevima.

### Validacija

Serverska validacija provjerava:

- Ispravnost datuma.
- Da datum nije u budućnosti.
- Da je trajanje pozitivan cijeli broj.
- Da je udaljenost pozitivan konačan broj.
- Da vremenski uslovi pripadaju dozvoljenom skupu.
- Da zahtjev ne sadrži nepoznata polja.

Korisnik može mijenjati i brisati samo sopstvene prelaske.

### Najbrži prelazak

Najbrži prelazak određuje se na osnovu najmanjeg
trajanja evidentiranog prelaska određene staze.

U slučaju jednakog trajanja koristi se datum prelaska,
a zatim identifikator zapisa za determinističko sortiranje.

### API rute

| Metoda | Ruta | Namjena |
|---|---|---|
| POST | /api/trails/{id}/crossings | Evidentiranje prelaska |
| GET | /api/trails/{id}/crossings | Pregled prelazaka staze |
| GET | /api/users/me/crossings | Lični dnevnik |
| PUT | /api/crossings/{id} | Izmjena prelaska |
| DELETE | /api/crossings/{id} | Brisanje prelaska |
| POST | /api/crossings/{id}/image | Izmjena fotografije |

### Backend fajlovi

- engine/models/trail_crossing.py
- engine/services/crossing_service.py
- engine/routes/crossing_routes.py

### Frontend fajlovi

- client/src/components/CrossingForm.jsx
- client/src/components/TrailCrossings.jsx
- client/src/pages/DiaryPage.jsx

## 3. Komentari sa fotografijama

Planinari i autori mogu komentarisati staze drugih autora.

Komentar sadrži naslov, tekst i opcionu fotografiju.

Za slanje komentara sa fotografijom koristi se
multipart/form-data format.

Fotografije se validiraju pomoću biblioteke Pillow.

Podržani formati su JPEG, PNG i WEBP.
Maksimalna veličina fotografije je 5 MB.

Fotografije se čuvaju u odgovarajućem direktorijumu
unutar engine/uploads.

### Email obavještenja

Nakon uspješnog čuvanja komentara kreira se zahtjev
za slanje email obavještenja autoru staze.

Email sadrži:

- Ime korisnika koji je ostavio komentar.
- Naziv staze.
- Naslov komentara.
- Tekst komentara.

Zahtjev za slanje emaila dodaje se u Redis red.

Poseban email worker preuzima zahtjeve i šalje poruke.

U lokalnom razvojnom okruženju koristi se Mailpit,
dostupan na adresi http://localhost:8025.

Neuspješno dodavanje email zahtjeva u Redis ne poništava
prethodno uspješno sačuvan komentar.

### API rute

| Metoda | Ruta | Namjena |
|---|---|---|
| GET | /api/trails/{id}/comments | Pregled komentara |
| POST | /api/trails/{id}/comments | Dodavanje komentara |

### Relevantni fajlovi

- engine/models/comment.py
- engine/routes/comment_routes.py
- engine/services/email_service.py
- engine/services/image_service.py
- client/src/components/TrailComments.jsx

## 4. Popularne planinarske staze

Popularne staze prikazuju se na stranici za istraživanje
planinarskih staza.

Rangiranje koristi sljedeće kriterijume:

1. Prosječnu ocjenu staze, opadajuće.
2. Broj ocjena, opadajuće.
3. Broj dodavanja u omiljene, opadajuće.
4. Identifikator staze, rastuće.

U rangiranje ulaze staze koje imaju najmanje jednu
ocjenu ili su dodate u omiljene staze.

Prikazuje se najviše deset staza.

Podaci se izračunavaju pomoću SQLAlchemy ORM-a
i agregatnih funkcija baze podataka.

### Redis keš

Redis ključ:

    trails:popular:10

Vrijeme važenja keša:

    600 sekundi (10 minuta)

Prilikom zahtjeva prvo se provjerava Redis.

Ako podaci postoje, vraćaju se keširani rezultati.

Ako podaci ne postoje, rezultati se izračunavaju
iz PostgreSQL baze i čuvaju u Redis kešu.

Ako Redis nije dostupan, servis pokušava vratiti
rezultate direktno iz baze podataka.

### Invalidacija keša

Keš popularnih staza invalidira se nakon:

- Dodavanja ili izmjene ocjene.
- Dodavanja staze u omiljene.
- Uklanjanja staze iz omiljenih.
- Kreiranja staze.
- Izmjene staze.
- Izmjene fotografije staze.
- Brisanja staze.
- Brisanja korisničkog naloga.

Time se sprečava korišćenje zastarjelih rezultata
nakon relevantnih promjena u bazi.

### API ruta

GET /api/trails/popular

### Relevantni fajlovi

- engine/services/popular_trails_service.py
- engine/services/trail_service.py
- engine/services/admin_service.py
- engine/routes/trail_routes.py
- engine/routes/interaction_routes.py
- client/src/components/PopularTrails.jsx
- client/src/pages/TrailsPage.jsx

## 5. Integracija sa ostalim komponentama

Dnevnik prelazaka povezan je sa sistemom praćenja staza.

Nakon evidentiranja novog prelaska, integrisana verzija
aplikacije obavještava korisnike koji prate tu stazu.

Podaci iz dnevnika koriste se i za:

- Određivanje najvišeg osvojenog vrha autora.
- Izračunavanje ukupnog broja prelazaka.
- Određivanje najposjećenijeg planinskog masiva.
- Generisanje administrativnog PDF izvještaja.

Ove funkcionalnosti povezuju implementacije više
članica tima.

## 6. Testiranje

Automatizovani testovi obuhvataju:

- Validaciju podataka prelaska.
- Kreiranje, izmjenu i brisanje prelazaka.
- Kontrolu pristupa.
- Evidenciju najbržeg prelaska.
- Validaciju fotografija.
- Dodavanje komentara.
- Kreiranje email obavještenja.
- Redis cache hit i cache miss.
- Vrijeme važenja keša.
- Invalidaciju keša.
- Ponašanje u slučaju nedostupnosti Redisa.

Pokretanje svih backend testova:

    docker compose exec engine python -m pytest -q

Pokretanje testova komentara sa fotografijama:

    docker compose exec engine python -m pytest tests/test_comment_images.py -q

Pokretanje testova popularnih staza:

    docker compose exec engine python -m pytest tests/test_popular_trails.py -q

## 7. Korišćene tehnologije

- Python i Flask
- SQLAlchemy
- PostgreSQL
- Redis
- React
- Axios
- Pillow
- Docker Compose
- Pytest

## 8. Zaključak

Implementirane funkcionalnosti omogućavaju korisnicima
vođenje ličnog dnevnika planinarenja, razmjenu iskustava
putem komentara i pronalaženje popularnih staza.

Redis keširanje smanjuje broj ponovljenih upita prema
bazi podataka, dok asinhrono slanje emailova odvaja
slanje poruka od obrade korisničkog zahtjeva.
