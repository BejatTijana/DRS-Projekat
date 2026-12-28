
# Vremenski servis i integracija sistema

## 1. Pregled implementacije

Ovaj dio projekta TRAG obuhvata:

- Integraciju spoljnog vremenskog API-ja.
- Prikaz trenutnih vremenskih uslova.
- Prikaz trodnevne vremenske prognoze.
- Validaciju geografskih koordinata.
- Obradu grešaka spoljnog servisa.
- Povezivanje vremenskog servisa sa Redis kešom.
- Povezivanje sa Circuit Breaker mehanizmom.
- Integraciju funkcionalnosti svih članica tima.
- Završno automatizovano testiranje.

## 2. Open-Meteo API

Za preuzimanje vremenskih podataka koristi se
javno dostupan Open-Meteo API.

Adresa servisa:

    https://api.open-meteo.com/v1/forecast

Dokumentacija:

    https://open-meteo.com/en/docs

Za korišćeni javni endpoint nije potreban API ključ.

Vremenski podaci preuzimaju se na osnovu
geografskih koordinata najviše tačke staze.

Svaka planinarska staza sadrži:

- Geografsku širinu.
- Geografsku dužinu.
- Nadmorsku visinu najviše tačke.

Geografske koordinate koriste se kao parametri
prilikom slanja zahtjeva vremenskom servisu.

## 3. Arhitektura komunikacije

React klijent ne komunicira direktno
sa Open-Meteo API-jem.

Svi zahtjevi prolaze kroz Flask Engine.

Tok komunikacije:

    React Client
         |
         | REST API
         v
    Flask Engine
         |
         | Weather Service
         v
    Redis Cache
         |
         | Cache miss
         v
    Circuit Breaker
         |
         v
    Open-Meteo API

Engine je odgovoran za:

- Validaciju zahtjeva.
- Preuzimanje koordinata staze iz baze.
- Komunikaciju sa spoljnim API-jem.
- Obradu vremenskih podataka.
- Keširanje rezultata.
- Obradu grešaka.
- Vraćanje rezultata klijentu.

Na ovaj način klijent je nezavisan od
direktne komunikacije sa spoljnim servisom.

## 4. Trenutni vremenski uslovi

Za najvišu tačku planinarske staze
preuzimaju se sljedeći podaci:

| Podatak | Jedinica |
|---|---|
| Temperatura | °C |
| Brzina vjetra | km/h |
| Količina padavina | mm |
| Vidljivost | m |
| Vremenski kod | WMO kod |

Temperatura, brzina vjetra, padavine
i vremenski kod preuzimaju se iz current
dijela odgovora Open-Meteo servisa.

Vidljivost se određuje na osnovu satnih
podataka za odgovarajući vremenski interval.

Ako podatak o vidljivosti nije dostupan,
vraća se null vrijednost.

## 5. Trodnevna vremenska prognoza

Za svaki dan prognoze preuzimaju se:

- Minimalna temperatura.
- Maksimalna temperatura.
- Vremenski kod.
- Ukupna količina padavina.
- Maksimalna brzina vjetra.

Parametar forecast_days postavljen je na 3.

Vremenski podaci preuzimaju se u UTC
vremenskoj zoni radi dosljedne obrade.

Satna prognoza koristi se i za analizu
potencijalno opasnih vremenskih uslova
u okviru weather workera.

## 6. Validacija geografskih koordinata

Prije slanja zahtjeva provjerava se
ispravnost geografskih koordinata.

Dozvoljene vrijednosti:

| Koordinata | Opseg |
|---|---|
| Geografska širina | -90 do 90 |
| Geografska dužina | -180 do 180 |

Koordinate moraju biti konačne numeričke vrijednosti.

Neispravne koordinate ne smiju rezultovati
slanjem zahtjeva spoljnom API-ju.

## 7. Komunikacija sa spoljnim API-jem

Za slanje HTTP zahtjeva koristi se
Python standardna biblioteka urllib.

Nije potrebno instalirati dodatnu biblioteku
za komunikaciju sa vremenskim servisom.

Servis formira URL zahtjeva sa odgovarajućim
parametrima i preuzima JSON odgovor.

Podrazumijevano maksimalno vrijeme čekanja
na odgovor iznosi pet sekundi.

Obrađuju se sljedeće situacije:

- Nedostupnost spoljnog servisa.
- Prekoračenje vremena čekanja.
- Mrežne greške.
- Neispravan JSON odgovor.
- Nepotpuni ili neispravni vremenski podaci.
- Greške koje prijavljuje Open-Meteo API.

Za greške vremenskog servisa koristi se
poseban izuzetak WeatherUnavailableError.

## 8. Integracija sa Redis kešom

Vremenski servis povezan je sa servisom
za Redis keširanje vremenskih podataka.

Prije svakog poziva spoljnom API-ju
provjerava se postojanje primarnog keša.

Ako keširani podaci postoje, vraćaju se
bez dodatnog poziva Open-Meteo servisu.

Ako podaci ne postoje, zahtjev se izvršava
preko Circuit Breaker mehanizma.

Uspješno preuzeti vremenski podaci
čuvaju se u primarnom i rezervnom kešu.

Primarni keš važi 30 minuta.

Rezervni keš važi šest sati.

Vremenski servis vraća informaciju
o porijeklu vremenskih podataka.

Podržane vrijednosti polja source:

- open-meteo
- cache
- backup

Polje stale označava da li su podaci
preuzeti iz rezervnog keša.

| Izvor | stale |
|---|---|
| Open-Meteo | false |
| Primarni keš | false |
| Rezervni keš | true |

Rezervni podaci koriste se kada svježi
vremenski podaci nisu dostupni.

Ako Redis nije dostupan, vremenski servis
vraća informaciju o nedostupnosti prognoze.

Ovakav pristup sprečava zaobilaženje
zajedničkog Circuit Breaker mehanizma.

## 9. Integracija sa Circuit Breaker mehanizmom

Vremenski servis koristi zajednički
Circuit Breaker implementiran u Redisu.

Pozivi prema Open-Meteo API-ju izvršavaju se
preko funkcije call_with_circuit_breaker.

Kada je Circuit Breaker otvoren,
novi pozivi spoljnom API-ju nisu dozvoljeni.

U tom slučaju vremenski servis pokušava
vratiti prethodno sačuvane rezervne podatke.

Ako rezervni podaci ne postoje,
prognoza se označava kao nedostupna.

Detaljna dokumentacija Circuit Breaker
mehanizma nalazi se u fajlu:

    docs/WEATHER_RESILIENCE.md

## 10. API ruta vremenskog servisa

GET /api/trails/{id}/weather

Ruta zahtijeva važeći JWT pristupni token.

Identifikator staze koristi se za
pronalaženje staze u PostgreSQL bazi.

Geografske koordinate preuzimaju se
iz pronađenog zapisa staze.

### Uspješan odgovor

HTTP status 200.

Odgovor sadrži:

- Informaciju o dostupnosti prognoze.
- Identifikator staze.
- Naziv staze.
- Nadmorsku visinu najviše tačke.
- Trenutne vremenske uslove.
- Satnu vremensku prognozu.
- Trodnevnu vremensku prognozu.
- Mjerne jedinice.
- Vrijeme preuzimanja podataka.
- Izvor podataka.
- Informaciju o zastarjelosti podataka.

### HTTP statusi

| Status | Značenje |
|---|---|
| 200 | Vremenski podaci dostupni |
| 400 | Neispravne koordinate |
| 401 | Nedostaje važeća autentifikacija |
| 404 | Staza nije pronađena |
| 503 | Vremenski servis nije dostupan |

Nedostupnost vremenskog servisa ne treba
da onemogući korišćenje ostalih funkcionalnosti
na stranici planinarske staze.

## 11. Frontend implementacija

Za prikaz vremenskih podataka koristi se
React komponenta TrailWeather.

Komponenta se prikazuje na stranici
pojedinačne planinarske staze.

Prikazuju se:

- Trenutna temperatura.
- Brzina vjetra.
- Količina padavina.
- Vidljivost.
- Opis vremenskih uslova.
- Trodnevna vremenska prognoza.
- Vrijeme posljednjeg preuzimanja podataka.
- Izvor vremenskih podataka.

Vremenski kodovi pretvaraju se u
korisniku razumljive opise i ikone.

Za vizuelni prikaz koriste se Lucide ikone.

Korisnik može ponovo zatražiti
vremenske podatke pomoću dugmeta za osvježavanje.

Osvježavanje ne zaobilazi serverski Redis keš.

### Stanja komponente

Komponenta podržava:

- Učitavanje vremenskih podataka.
- Uspješan prikaz vremenske prognoze.
- Prikaz rezervnih vremenskih podataka.
- Prikaz upozorenja o zastarjelosti.
- Prikaz poruke o nedostupnosti servisa.

Za prekid nepotrebnih zahtjeva koristi se
AbortController.

Maksimalno vrijeme čekanja frontend
zahtjeva iznosi 15 sekundi.

Vremenska prognoza predstavlja procjenu
uslova na osnovu geografskih koordinata.

Ne predstavlja garanciju stvarnih uslova
na terenu niti bezbjednosti planinarenja.

### Relevantni frontend fajlovi

- client/src/components/TrailWeather.jsx
- client/src/components/TrailWeather.css
- client/src/pages/TrailDetailsPage.jsx
- client/src/services/api.js

## 12. Integracija sa weather workerom

Weather worker koristi isti vremenski servis
kao REST ruta za prikaz vremenske prognoze.

Time se izbjegava implementiranje
odvojenog sistema za preuzimanje podataka.

Obje funkcionalnosti koriste:

- Isti primarni Redis keš.
- Isti rezervni Redis keš.
- Isti Circuit Breaker.
- Isti Open-Meteo API.

Worker analizira vremenske podatke
za staze koje imaju pratioce.

Ako vremenski servis vrati zastarjele
rezervne podatke, worker ih ne koristi
za generisanje novih upozorenja.

Na ovaj način smanjuje se broj poziva
prema spoljnom servisu i izbjegava slanje
upozorenja na osnovu zastarjelih podataka.

## 13. Integracija funkcionalnosti članica tima

Završna integracija izvršena je
na posebnoj Git grani:

    integration/final

Integrisane razvojne grane:

- feature/trail-diary
- feature/weather-integration
- feature/weather-resilience
- feature/trail-following

Tokom integracije riješeni su konflikti
u zajedničkim backend i frontend fajlovima.

### Backend integracija

Objedinjeni su:

- SQLAlchemy modeli.
- Flask Blueprint rute.
- Konfiguracija aplikacije.
- Redis servisi.
- Vremenski servis.
- Servisi za obavještavanje.
- Administrativni servisi.
- Servisi za upravljanje stazama.
- Pozadinski procesi.

### Frontend integracija

Objedinjeni su:

- React Router rute.
- Navigaciona traka.
- Kontekst autentifikacije.
- Kontekst korisničkih obavještenja.
- Prikaz pojedinačne staze.
- Prikaz vremenskih uslova.
- Dnevnik prelazaka.
- Praćenje staza.
- Javni profili autora.
- Administrativni izvještaji.

### Integracija dnevnika i obavještenja

Nakon uspješnog evidentiranja prelaska
poziva se servis za obavještavanje pratilaca.

Prelazak se prvo čuva u PostgreSQL bazi.

Zatim se kreiraju obavještenja za korisnike
koji prate odgovarajuću stazu.

Greška u sistemu obavještenja ne poništava
prethodno uspješno sačuvan prelazak.

### Integracija Redis keševa

Objedinjena je invalidacija keševa
popularnih staza i najbolje ocijenjenih autora.

Relevantne promjene podataka pokreću
invalidaciju odgovarajućih keševa.

## 14. Automatizovano testiranje

Testovi vremenskog servisa obuhvataju:

- Validaciju geografskih koordinata.
- Formiranje URL zahtjeva.
- Obradu Open-Meteo odgovora.
- Preuzimanje trenutnih vremenskih uslova.
- Obradu vidljivosti.
- Obradu trodnevne prognoze.
- Obradu mrežnih grešaka.
- Prekoračenje vremena čekanja.
- Kontrolu pristupa API ruti.
- Nepostojeće planinarske staze.
- Primarni Redis keš.
- Rezervni Redis keš.
- Nedostupnost vremenskog servisa.
- Nedostupnost Redisa.
- Integraciju sa Circuit Breaker mehanizmom.

Pokretanje testova vremenskog servisa:

    docker compose exec engine python -m pytest tests/test_weather.py -q

Pokretanje svih backend testova:

    docker compose exec engine python -m pytest -q

### Rezultati integracionog testiranja

Datum testiranja: 28.12.2026.

Ciljani testovi vremenskih servisa,
otpornosti i obavještenja:

    122 passed in 7.41s

Kompletan skup backend testova:

    599 passed in 176.50s

Svi automatizovani backend testovi
uspješno su izvršeni.

### Frontend build

Pokretanje produkcionog builda:

    docker compose exec client npm run build

Frontend build uspješno je izvršen.

Prilikom builda prijavljeno je upozorenje
o veličini JavaScript paketa.

Upozorenje nije spriječilo generisanje
produkcione verzije frontend aplikacije.

### Preostale provjere

Završno funkcionalno testiranje obuhvata:

- Provjeru integrisane aplikacije kroz interfejs.
- Komunikaciju između više korisnika.
- WebSocket obavještenja u realnom vremenu.
- Pokretanje i provjeru weather workera.
- Simulaciju vremenskih upozorenja.
- Provjeru aplikacije na računarima svih članica.

Ove provjere potrebno je završiti prije
konačnog spajanja integracione grane na main.

## 15. Relevantni backend fajlovi

- engine/services/weather_service.py
- engine/services/weather_cache_service.py
- engine/services/circuit_breaker.py
- engine/services/weather_alert_service.py
- engine/routes/weather_routes.py
- engine/routes/crossing_routes.py
- engine/config.py
- engine/app.py
- engine/tests/test_weather.py
- engine/tests/test_weather_alerts.py

## 16. Korišćene tehnologije

- Python
- Flask
- SQLAlchemy
- PostgreSQL
- Redis
- Open-Meteo API
- urllib
- JSON
- JWT
- React
- Axios
- Lucide
- Docker Compose
- Pytest
- Git
- GitHub

## 17. Zaključak

Implementirani vremenski servis omogućava
korisnicima pregled vremenskih uslova
na najvišoj tački planinarske staze.

Redis keširanje i Circuit Breaker povećavaju
otpornost sistema na nedostupnost spoljnog API-ja.

Integracijom vremenskog servisa, dnevnika,
praćenja staza, obavještenja i administrativnih
funkcionalnosti formirana je zajednička
funkcionalna cjelina projekta TRAG.

Uspješno izvršavanje 599 automatizovanih testova
predstavlja osnovu za završno funkcionalno
testiranje aplikacije.
