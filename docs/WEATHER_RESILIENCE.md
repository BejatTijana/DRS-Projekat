# Otpornost vremenskog servisa i sistem obavještenja

## 1. Pregled implementacije

Ovaj dio projekta TRAG obuhvata:

- Redis keširanje vremenske prognoze.
- Rezervno čuvanje vremenskih podataka.
- Circuit Breaker mehanizam.
- Periodičnu provjeru vremenskih uslova.
- Automatsko generisanje vremenskih upozorenja.
- Sprečavanje duplih upozorenja.
- Trajno čuvanje korisničkih obavještenja.
- WebSocket komunikaciju u realnom vremenu.

## 2. Redis keš vremenske prognoze

Vremenski podaci dobijeni od spoljnog servisa
Open-Meteo čuvaju se u Redis kešu.

Cilj keširanja je smanjenje broja poziva prema
spoljnom API-ju i ubrzavanje prikaza vremenske prognoze.

### Formiranje ključeva

Geografska širina i dužina najviše tačke staze
zaokružuju se na dvije decimale.

Format ključa primarnog keša:

    weather:forecast:{latitude}:{longitude}

Format ključa rezervnog keša:

    weather:backup:{latitude}:{longitude}

Staze sa istim zaokruženim koordinatama mogu
koristiti zajedničke vremenske podatke.

### Vrijeme važenja podataka

| Vrsta keša | TTL |
|---|---|
| Primarni keš | 1800 sekundi |
| Rezervni keš | 21600 sekundi |

Primarni keš važi 30 minuta, dok rezervni
keš važi šest sati.

Podaci se serijalizuju u JSON format.

Primarni i rezervni keš ažuriraju se zajedno
pomoću Redis transakcije.

### Način rada

1. Provjerava se postojanje primarnog keša.
2. Ako podaci postoje, vraćaju se iz Redisa.
3. Ako podaci ne postoje, pokušava se poziv API-ja
   preko Circuit Breaker mehanizma.
4. Uspješno dobijeni podaci čuvaju se u oba keša.
5. Ako API nije dostupan, koristi se rezervni keš.
6. Rezervni podaci označavaju se kao zastarjeli.
7. Ako nema rezervnih podataka, vraća se informacija
   da vremenska prognoza trenutno nije dostupna.

Ovaj način rada ostvaren je povezivanjem servisa
za vremensku prognozu i servisa za otpornost
tokom zajedničke integracije projekta.

## 3. Circuit Breaker

Circuit Breaker štiti aplikaciju od ponovljenih
neuspješnih poziva prema spoljnom vremenskom API-ju.

Stanje mehanizma čuva se u Redisu, tako da ga
dijele Engine i pozadinski weather worker.

### CLOSED

Predstavlja normalno stanje rada.

Pozivi prema API-ju su dozvoljeni.

Uspješan poziv resetuje brojač neuspješnih poziva.

Nakon pet uzastopnih evidentiranih neuspjeha
Circuit Breaker prelazi u OPEN stanje.

### OPEN

Pozivi prema spoljnom API-ju nisu dozvoljeni.

Period oporavka traje 60 sekundi.

Za to vrijeme aplikacija može koristiti
prethodno sačuvane vremenske podatke.

Ako rezervni podaci ne postoje, korisniku se
prikazuje informacija o nedostupnosti prognoze.

### HALF_OPEN

Nakon isteka perioda oporavka, pri sljedećem
zahtjevu Circuit Breaker prelazi u HALF_OPEN stanje.

Dozvoljava se jedan probni poziv prema API-ju.

Ako je poziv uspješan, stanje prelazi u CLOSED.

Ako poziv nije uspješan, stanje se vraća u OPEN
i ponovo počinje period oporavka.

Redis SET NX i vremenski ograničen probni ključ
sprečavaju istovremeno izvršavanje više probnih poziva.

### Redis ključevi

- weather:circuit:state
- weather:circuit:failures
- weather:circuit:probe
- weather:circuit:state:cooldown

Za atomske promjene stanja koriste se Lua skripte
koje se izvršavaju unutar Redisa.

### Konfiguracija

| Parametar | Vrijednost |
|---|---|
| WEATHER_API_TIMEOUT | 5 sekundi |
| WEATHER_FAILURE_THRESHOLD | 5 |
| WEATHER_RECOVERY_TIMEOUT | 60 sekundi |
| WEATHER_CACHE_TTL | 1800 sekundi |
| WEATHER_BACKUP_TTL | 21600 sekundi |

## 4. Weather worker

Weather worker predstavlja poseban pozadinski proces
koji periodično provjerava vremenske uslove.

Pokreće se kao poseban Docker Compose servis.

Naziv servisa:

    weather-worker

Ulazni Python fajl:

    engine/weather_worker.py

Podrazumijevani interval provjere iznosi 30 minuta.

Worker provjerava samo staze koje imaju najmanje
jednog pratioca.

### Tok izvršavanja

1. Pronalaze se staze koje korisnici prate.
2. Preuzimaju se koordinate najviše tačke staze.
3. Poziva se zajednički vremenski servis.
4. Analizira se prognoza za naredna 24 sata.
5. Detektuju se potencijalno opasni vremenski uslovi.
6. Pronalaze se pratioci staze.
7. Provjerava se da li je upozorenje već poslato.
8. Kreiraju se nova obavještenja.
9. Obavještenja se distribuiraju korisnicima.

Worker koristi isti Redis keš i Circuit Breaker
kao servis za prikaz vremenske prognoze.

Zastarjeli rezervni podaci ne koriste se za
generisanje novih vremenskih upozorenja.

Ako vremenski servis nije dostupan, prekida se
trenutni ciklus vremenske provjere.

## 5. Detekcija vremenskih upozorenja

Analiziraju se satni vremenski podaci
za naredna 24 sata.

Podržane su tri vrste upozorenja.

### Grmljavina

Detektuje se na osnovu Open-Meteo vremenskih kodova:

- 95
- 96
- 99

### Jak vjetar

Upozorenje se generiše kada prognozirana brzina
vjetra dostigne ili premaši 60 km/h.

### Obilne padavine

Upozorenje se generiše kada prognozirana količina
padavina dostigne ili premaši 10 mm u satu.

Granične vrijednosti mogu se podesiti
u konfiguraciji aplikacije.

### Konfiguracija

| Parametar | Vrijednost |
|---|---|
| WEATHER_CHECK_INTERVAL | 1800 sekundi |
| WEATHER_WIND_THRESHOLD | 60 km/h |
| WEATHER_RAIN_THRESHOLD | 10 mm |
| WEATHER_ALERT_TTL | 86400 sekundi |

Upozorenje sadrži naziv staze, vrstu vremenske
opasnosti i preporuku za provjeru uslova prije polaska.

Vremenska upozorenja predstavljaju informativnu
funkcionalnost, a ne garanciju bezbjednosti na stazi.

## 6. Sprečavanje duplih upozorenja

Za sprečavanje ponovljenih upozorenja koristi se Redis.

Format ključa:

    weather:alert:{trail_id}:{user_id}:{alert_type}

Ključ sadrži:

- Identifikator staze.
- Identifikator korisnika.
- Vrstu vremenskog upozorenja.

Vrijeme važenja ključa iznosi 24 sata.

Prilikom kreiranja upozorenja koristi se
atomska Redis SET NX operacija.

Ako ključ već postoji, novo upozorenje iste vrste
za istog korisnika i stazu neće biti kreirano.

Ako čuvanje obavještenja ne uspije, pokušava se
uklanjanje rezervisanog Redis ključa.

Ovaj mehanizam ograničava ponavljanje upozorenja,
ali može potisnuti i novi događaj iste vrste
unutar perioda od 24 sata.

## 7. Sistem korisničkih obavještenja

Obavještenja se trajno čuvaju u PostgreSQL bazi.

Model Notification predstavlja jedno obavještenje.

Naziv tabele:

    notifications

Model sadrži:

- Identifikator obavještenja.
- Identifikator korisnika.
- Identifikator povezane staze.
- Vrstu obavještenja.
- Naslov.
- Tekst poruke.
- Status pročitanosti.
- Vrijeme kreiranja.

Podržane vrste obavještenja:

- weather_alert
- new_crossing

Obavještenja o novim prelascima povezana su
sa dnevnikom prelazaka i praćenjem staza
tokom zajedničke integracije.

Korisnik može pregledati svoja obavještenja
i označiti ih kao pročitana.

Obavještenja ostaju dostupna i korisnicima
koji nisu bili prijavljeni u trenutku slanja.

## 8. WebSocket komunikacija

Za komunikaciju u realnom vremenu koristi se
Flask-Sock biblioteka.

WebSocket ruta za korisnička obavještenja:

    /ws/notifications

WebSocket ruta za administratorska obavještenja:

    /ws/admin

Klijent nakon uspostavljanja konekcije šalje
JWT pristupni token.

Server provjerava:

- Ispravnost tokena.
- Vrijeme važenja tokena.
- Da token nije opozvan.
- Postojanje korisnika.
- Odgovarajuću korisničku ulogu.

Nakon autentifikacije uspostavlja se pretplata
na odgovarajući Redis Pub/Sub kanal.

### Redis Pub/Sub

Format korisničkog kanala:

    drs:user:{user_id}:notifications

Administratorski kanal:

    drs:admin:notifications

Kada se kreira korisničko obavještenje,
ono se prvo čuva u PostgreSQL bazi.

Nakon uspješnog čuvanja objavljuje se poruka
na odgovarajućem Redis kanalu.

WebSocket servis prima poruku i prosljeđuje
je povezanom klijentu.

Redis Pub/Sub služi za trenutnu distribuciju,
dok PostgreSQL obezbjeđuje trajno čuvanje.

### Frontend

Na navigacionoj traci prikazuje se zvonce
sa brojem nepročitanih obavještenja.

Korisnik može otvoriti stranicu obavještenja,
filtrirati obavještenja i označiti ih kao pročitana.

Frontend pokušava ponovo uspostaviti WebSocket
konekciju nakon prekida veze.

Podaci se dodatno osvježavaju REST zahtjevima,
čime se omogućava preuzimanje propuštenih obavještenja.

## 9. API rute

| Metoda | Ruta | Namjena |
|---|---|---|
| GET | /api/notifications | Pregled obavještenja |
| GET | /api/notifications/unread-count | Broj nepročitanih |
| PUT | /api/notifications/{id}/read | Označavanje pročitanog |
| PUT | /api/notifications/read-all | Označavanje svih pročitanih |
| WebSocket | /ws/notifications | Korisnička obavještenja |
| WebSocket | /ws/admin | Administratorska obavještenja |

## 10. Relevantni fajlovi

### Backend

- engine/config.py
- engine/models/notification.py
- engine/services/weather_cache_service.py
- engine/services/circuit_breaker.py
- engine/services/weather_alert_service.py
- engine/services/notification_service.py
- engine/routes/notification_routes.py
- engine/routes/websocket_routes.py
- engine/weather_worker.py
- docker-compose.yml

### Frontend

- client/src/services/notificationSocket.js
- client/src/context/NotificationContext.jsx
- client/src/components/NotificationBell.jsx
- client/src/pages/NotificationsPage.jsx

## 11. Pokretanje weather workera

Iz korijenskog direktorijuma projekta:

    docker compose up -d --build weather-worker

Provjera statusa:

    docker compose ps weather-worker

Pregled logova:

    docker compose logs --tail=50 weather-worker

Zaustavljanje workera:

    docker compose stop weather-worker

Worker treba pokretati na integrisanoj verziji
projekta koja sadrži vremenski servis i model
za praćenje staza.

## 12. Testiranje

Automatizovani testovi obuhvataju:

- Formiranje Redis ključeva.
- Zaokruživanje geografskih koordinata.
- Čuvanje i čitanje vremenskih podataka.
- Primarni i rezervni keš.
- Vrijeme važenja keša.
- Prelaze između stanja Circuit Breakera.
- Ograničavanje probnih poziva.
- Detekciju vremenskih upozorenja.
- Provjeru vremenskog intervala od 24 sata.
- Sprečavanje duplih upozorenja.
- Odbijanje zastarjelih vremenskih podataka.
- Kreiranje korisničkih obavještenja.
- Kontrolu pristupa obavještenjima.

Pokretanje testova vremenskog keša:

    docker compose exec engine python -m pytest tests/test_weather_cache.py -q

Pokretanje testova Circuit Breakera:

    docker compose exec engine python -m pytest tests/test_circuit_breaker.py -q

Pokretanje testova vremenskih upozorenja:

    docker compose exec engine python -m pytest tests/test_weather_alerts.py -q

Pokretanje svih backend testova:

    docker compose exec engine python -m pytest -q

## 13. Korišćene tehnologije

- Python
- Flask
- Flask-Sock
- SQLAlchemy
- PostgreSQL
- Redis
- Redis Pub/Sub
- Lua
- JWT
- React
- WebSocket
- Docker Compose
- Pytest

## 14. Zaključak

Implementirani sistem povećava otpornost aplikacije
na nedostupnost spoljnog vremenskog servisa.

Redis keširanje smanjuje broj API poziva,
dok Circuit Breaker sprečava ponavljanje
neuspješnih zahtjeva tokom perioda nedostupnosti.

Poseban weather worker omogućava periodičnu
analizu vremenskih uslova bez direktne interakcije
korisnika sa aplikacijom.

Kombinacija PostgreSQL baze, Redis Pub/Sub
mehanizma i WebSocket komunikacije omogućava
trajno čuvanje i distribuciju obavještenja
u realnom vremenu.
