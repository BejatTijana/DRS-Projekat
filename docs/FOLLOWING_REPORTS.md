# Praćenje staza, profili autora i administrativni izvještaji

## 1. Pregled implementacije

Ovaj dio projekta TRAG obuhvata:

- Praćenje planinarskih staza.
- Prestanak praćenja planinarskih staza.
- Pregled praćenih staza.
- Obavještenja o novim prelascima.
- Javne profile autora.
- Statistiku autora.
- Evidenciju najvišeg osvojenog vrha.
- Administrativnu statistiku.
- Generisanje PDF izvještaja u posebnom procesu.
- Redis keširanje najbolje ocijenjenih autora.

## 2. Praćenje planinarskih staza

Planinari i autori mogu pratiti planinarske staze
za koje žele primati obavještenja o novim prelascima
i potencijalno opasnim vremenskim uslovima.

Praćenje staza predstavlja posebnu funkcionalnost
u odnosu na dodavanje staza u omiljene.

Omiljene staze služe za čuvanje korisničkog izbora,
dok praćenje omogućava primanje obavještenja.

### Model podataka

Model TrailFollow predstavlja vezu između
korisnika i planinarske staze.

Podaci se čuvaju u PostgreSQL tabeli:

    trail_follows

Model sadrži:

- Identifikator zapisa.
- Identifikator korisnika.
- Identifikator staze.
- Vrijeme početka praćenja.

Jedinstveno ograničenje nad identifikatorima
korisnika i staze sprečava dupliranje zapisa.

Strani ključevi povezuju zapis sa korisnikom
i planinarskom stazom.

Brisanjem korisnika ili staze brišu se
i odgovarajući zapisi o praćenju.

### Kontrola pristupa

Praćenje je dostupno korisnicima sa ulogama:

- hiker
- author

Administrator nema mogućnost praćenja staza.

Autor može pratiti i sopstvenu stazu.

Za pristup funkcionalnosti potreban je
važeći JWT pristupni token.

### API rute

| Metoda | Ruta | Namjena |
|---|---|---|
| POST | /api/trails/{id}/follow | Praćenje staze |
| DELETE | /api/trails/{id}/follow | Prestanak praćenja |
| GET | /api/trails/{id}/follow | Status praćenja |
| GET | /api/users/me/following | Pregled praćenih staza |

Ponovljeni zahtjev za praćenje iste staze
ne kreira dodatni zapis u bazi.

### Frontend

Na stranici pojedinačne staze nalazi se
dugme za praćenje ili prestanak praćenja.

Stranica Praćene staze prikazuje staze
koje prijavljeni korisnik trenutno prati.

Korisnik može prestati pratiti stazu
direktno sa te stranice.

### Relevantni fajlovi

- engine/models/trail_follow.py
- engine/routes/follow_routes.py
- client/src/components/TrailFollow.jsx
- client/src/pages/FollowingPage.jsx

## 3. Obavještenja o novim prelascima

Kada korisnik evidentira novi prelazak staze,
potrebno je obavijestiti korisnike koji je prate.

Za ovu funkcionalnost implementiran je servis:

    crossing_notification_service.py

### Tok izvršavanja

1. Korisnik evidentira novi prelazak.
2. Prelazak se uspješno čuva u PostgreSQL bazi.
3. Pronalaze se korisnici koji prate stazu.
4. Iz liste se izuzima korisnik koji je
   evidentirao prelazak.
5. Za svakog odgovarajućeg pratioca kreira se
   korisničko obavještenje.
6. Obavještenje se čuva u PostgreSQL bazi.
7. Obavještenje se distribuira preko Redis Pub/Sub
   i WebSocket komunikacije.

Obavještenje sadrži ime korisnika koji je
evidentirao prelazak i naziv planinarske staze.

Vrsta obavještenja:

    new_crossing

Korisnik koji je evidentirao prelazak
ne dobija obavještenje o sopstvenoj aktivnosti.

Greška prilikom slanja pojedinačnog obavještenja
ne treba da poništi već sačuvani prelazak.

### Integracija

Servis za obavještavanje povezan je sa dnevnikom
prelazaka tokom zajedničke integracije projekta.

Koristi zajednički model Notification i servis
za korisnička obavještenja.

Na ovaj način povezuju se implementacije
više članica tima.

### Relevantni fajlovi

- engine/services/crossing_notification_service.py
- engine/services/notification_service.py
- engine/models/notification.py
- engine/models/trail_follow.py
- engine/models/trail_crossing.py
- engine/routes/crossing_routes.py

## 4. Javni profili autora

Prijavljeni korisnici mogu pregledati
javne profile autora planinarskih staza.

Profil autora sadrži:

- Ime i prezime.
- Državu.
- Profilnu fotografiju.
- Datum pridruživanja aplikaciji.
- Ukupan broj objavljenih staza.
- Prosječnu ocjenu.
- Ukupan broj dobijenih ocjena.
- Najviši osvojeni vrh.
- Listu objavljenih staza.

Privatni podaci, poput email adrese,
datuma rođenja, adrese stanovanja i lozinke,
ne prikazuju se na javnom profilu.

### Prosječna ocjena autora

Prosječna ocjena autora računa se na osnovu
svih pojedinačnih ocjena njegovih objavljenih staza.

Koristi se SQL agregatna funkcija AVG.

Rezultat se zaokružuje na dvije decimale.

Svaka pojedinačna ocjena ima jednaku težinu,
bez obzira na to kojoj stazi pripada.

### Najviši osvojeni vrh

Najviši osvojeni vrh određuje se na osnovu
prelazaka evidentiranih u ličnom dnevniku autora.

Pronalaze se staze koje je autor prešao
i porede se njihove najveće nadmorske visine.

Staze se sortiraju prema najvećoj nadmorskoj
visini u opadajućem redoslijedu.

U slučaju jednakih visina koristi se
identifikator staze za deterministički izbor.

Ako autor nema evidentirane prelaske,
najviši osvojeni vrh nije dostupan.

Ovaj podatak ne zavisi od toga da li je autor
sam objavio stazu koju je prešao.

### API ruta

GET /api/authors/{id}

Ruta zahtijeva autentifikaciju.

Ako korisnik ne postoji ili nema ulogu autora,
vraća se HTTP status 404.

### Frontend

Profil autora može se otvoriti klikom
na ime autora na stranici planinarske staze.

Prikazuju se osnovni podaci, statistika,
najviši osvojeni vrh i objavljene staze.

### Relevantni fajlovi

- engine/services/author_service.py
- engine/routes/author_routes.py
- client/src/pages/AuthorProfilePage.jsx
- client/src/pages/AuthorProfilePage.css
- client/src/pages/TrailDetailsPage.jsx

## 5. Administrativna statistika

Administrator ima pristup statističkim
podacima o aplikaciji.

Prikazuju se:

- Ukupan broj planinara.
- Ukupan broj autora.
- Ukupan broj planinara i autora.
- Ukupan broj planinarskih staza.

Ukupan broj planinara i autora ne uključuje
administratorske naloge.

Statistički podaci izračunavaju se
na osnovu trenutnog stanja PostgreSQL baze.

### API ruta

GET /api/admin/statistics

Pristup je dozvoljen samo administratoru.

Ostalim autentifikovanim korisnicima
vraća se HTTP status 403.

Statistika se prikazuje na administratorskoj
stranici zajedno sa zahtjevima za ulogu autora
i upravljanjem korisničkim nalozima.

## 6. Administrativni PDF izvještaj

Administrator može generisati i preuzeti
statistički izvještaj u PDF formatu.

Izvještaj sadrži:

- Pet najbolje ocijenjenih autora.
- Prosječnu ocjenu svakog autora.
- Broj dobijenih ocjena.
- Najposjećeniji planinski masiv.
- Broj prelazaka najposjećenijeg masiva.
- Ukupan broj evidentiranih prelazaka.
- Datum generisanja izvještaja.

### Rangiranje autora

Autori se rangiraju prema:

1. Prosječnoj ocjeni, opadajuće.
2. Ukupnom broju ocjena, opadajuće.
3. Identifikatoru autora, rastuće.

U rangiranje ulaze autori koji imaju
najmanje jednu ocjenu objavljene staze.

Prikazuje se najviše pet autora.

### Najposjećeniji planinski masiv

Najposjećeniji planinski masiv određuje se
na osnovu evidentiranih prelazaka staza.

Prelasci se grupišu prema planinskom masivu
kojem pripada odgovarajuća staza.

Masiv sa najvećim brojem prelazaka
predstavlja najposjećeniji masiv.

U slučaju jednakog broja prelazaka
koristi se abecedni redoslijed naziva masiva.

### Generisanje PDF dokumenta

Za generisanje dokumenta koristi se
Python biblioteka ReportLab.

Dokument koristi A4 format i vizuelni
identitet aplikacije TRAG.

DejaVu fontovi omogućavaju ispravan prikaz
slova č, ć, š, ž i đ.

PDF se generiše u memoriji pomoću BytesIO,
bez potrebe za trajnim čuvanjem dokumenta
na disku servera.

## 7. Generisanje izvještaja u posebnom procesu

Generisanje PDF izvještaja izvršava se
u posebnom Python procesu.

Ulazni fajl procesa:

    engine/report_worker.py

Za pokretanje procesa koristi se
Python subprocess modul.

### Tok izvršavanja

1. Administrator šalje zahtjev za izvještaj.
2. Engine provjerava JWT token i ulogu korisnika.
3. Engine pokreće poseban Python proces.
4. Proces preuzima potrebne statističke podatke.
5. Proces generiše PDF dokument.
6. PDF sadržaj vraća se glavnom procesu.
7. Engine provjerava da li je rezultat PDF dokument.
8. Dokument se šalje klijentu za preuzimanje.

Maksimalno vrijeme izvršavanja procesa
iznosi 30 sekundi.

Ako proces ne uspije ili prekorači
dozvoljeno vrijeme, vraća se HTTP status 503.

Generisanje se izvršava u odvojenom procesu,
ali HTTP zahtjev čeka njegov rezultat.

### API ruta

GET /api/admin/report

Pristup je dozvoljen samo administratoru.

Naziv dokumenta:

    TRAG-izvjestaj.pdf

### Frontend

Administrator na administratorskoj stranici
bira opciju Generiši PDF izvještaj.

Frontend preuzima dokument kao binarni sadržaj
i omogućava njegovo čuvanje na računaru korisnika.

Tokom generisanja dugme je privremeno onemogućeno.

U slučaju greške prikazuje se odgovarajuća poruka.

### Relevantni fajlovi

- engine/services/report_service.py
- engine/services/admin_service.py
- engine/routes/admin_routes.py
- engine/report_worker.py
- engine/requirements.txt
- engine/Dockerfile
- client/src/pages/AdminPage.jsx

## 8. Redis keš najbolje ocijenjenih autora

Rezultati rangiranja autora čuvaju se u Redisu
radi smanjenja broja ponovljenih agregatnih upita.

Redis ključ:

    authors:top:5

Vrijeme važenja keša:

    600 sekundi (10 minuta)

### Način rada

1. Provjerava se postojanje podataka u Redisu.
2. Ako podaci postoje, vraćaju se iz keša.
3. Ako podaci ne postoje, rangiranje se
   izračunava iz PostgreSQL baze.
4. Rezultati se serijalizuju u JSON format.
5. Rezultati se čuvaju u Redisu sa definisanim TTL-om.

Ako Redis nije dostupan, servis pokušava
izračunati rezultate direktno iz baze.

### Invalidacija keša

Keš najbolje ocijenjenih autora invalidira se nakon:

- Dodavanja ili izmjene ocjene staze.
- Kreiranja planinarske staze.
- Izmjene planinarske staze.
- Brisanja planinarske staze.
- Izmjene profila autora.
- Odobravanja zahtjeva za ulogu autora.
- Brisanja korisničkog naloga.

Invalidacija uklanja prethodno sačuvane rezultate.

Pri narednom zahtjevu rezultati se ponovo
izračunavaju na osnovu trenutnih podataka.

### Relevantni fajlovi

- engine/services/author_cache_service.py
- engine/services/report_service.py
- engine/services/trail_service.py
- engine/services/user_service.py
- engine/services/admin_service.py
- engine/routes/interaction_routes.py

## 9. Bezbjednost

Za zaštitu implementiranih funkcionalnosti koriste se:

- JWT autentifikacija.
- Kontrola pristupa na osnovu korisničkih uloga.
- Serverska validacija zahtjeva.
- SQLAlchemy ORM.
- Ograničenja referencijalnog integriteta.
- Jedinstvena ograničenja u bazi.
- Ograničeno vrijeme izvršavanja PDF procesa.
- Ograničavanje javno dostupnih podataka autora.

Administrativne funkcionalnosti nisu dostupne
planinarima i autorima.

Korisnici ne mogu upravljati listama praćenih
staza drugih korisnika.

## 10. Testiranje

Automatizovani testovi obuhvataju:

- Praćenje i prestanak praćenja staze.
- Sprečavanje duplih zapisa.
- Pregled praćenih staza.
- Kontrolu pristupa.
- Obavještavanje pratilaca.
- Izuzimanje korisnika koji je evidentirao prelazak.
- Pregled javnog profila autora.
- Zaštitu privatnih podataka.
- Izračunavanje prosječne ocjene.
- Određivanje najvišeg osvojenog vrha.
- Administrativnu statistiku.
- Generisanje PDF dokumenta.
- Izvršavanje posebnog procesa.
- Redis cache hit i cache miss.
- Vrijeme važenja keša.
- Invalidaciju keša.

Pokretanje testova obavještenja o prelascima:

    docker compose exec engine python -m pytest tests/test_crossing_notifications.py -q

Pokretanje testova PDF izvještaja:

    docker compose exec engine python -m pytest tests/test_reports.py -q

Pokretanje testova keša autora:

    docker compose exec engine python -m pytest tests/test_author_cache.py -q

Pokretanje svih backend testova:

    docker compose exec engine python -m pytest -q

## 11. Korišćene tehnologije

- Python
- Flask
- SQLAlchemy
- PostgreSQL
- Redis
- Redis Pub/Sub
- JWT
- WebSocket
- React
- Axios
- ReportLab
- Subprocess
- Docker Compose
- Pytest

## 12. Zaključak

Implementirane funkcionalnosti omogućavaju
korisnicima praćenje planinarskih staza,
primanje obavještenja i pregled aktivnosti autora.

Administrativna statistika i PDF izvještaji
omogućavaju administratoru pregled aktivnosti
i popularnosti sadržaja unutar aplikacije.

Generisanje PDF dokumenta u posebnom procesu
odvaja izvršavanje izvještaja od glavnog procesa.

Redis keširanje smanjuje broj ponovljenih
agregatnih upita prema PostgreSQL bazi.

Integracijom sa dnevnikom prelazaka i sistemom
obavještenja ostvarena je saradnja između
različitih funkcionalnih cjelina projekta TRAG.
