# Gmina RAG Case Study

**Lokalny, audytowalny asystent RAG dla dokumentów gminnych z cienkimi klientami Raspberry Pi i centralnym serwerem GPU.**

Ten projekt jest **case study / proof of concept**, a nie gotowym wdrożeniem produkcyjnym. Celem jest zaprojektowanie, uruchomienie i zmierzenie lokalnego systemu RAG, który odpowiada na pytania dotyczące dokumentów gminnych, korzystając z bazy wektorowej, LangGraph oraz lokalnego modelu LLM, np. Gemma 4.

Projekt zakłada architekturę:

- **Raspberry Pi** jako cienki klient UI/UX w trybie kiosk,
- **lokalny serwer GPU** z kartą klasy RTX 4000 Ada 20 GB lub mocniejszą,
- **Qdrant** jako wektorowa baza danych,
- **LangGraph** jako orkiestrator procesu RAG,
- **lokalny LLM** obsługiwany przez `llama.cpp` albo `vLLM`,
- **metryki jakości odpowiedzi**: trafność retrievalu, zgodność odpowiedzi ze źródłami, poprawność cytowań i umiejętność odmowy odpowiedzi.

---

## 1. Cel projektu

Celem projektu jest zbudowanie demonstratora lokalnego asystenta wiedzy gminnej, który:

1. indeksuje dokumenty publiczne, np. PDF, DOCX, HTML, uchwały, zarządzenia, regulaminy, formularze i komunikaty,
2. pozwala zadawać pytania w języku naturalnym,
3. wyszukuje właściwe fragmenty dokumentów w bazie wektorowej,
4. generuje odpowiedź z użyciem lokalnego modelu LLM,
5. pokazuje źródła wykorzystane do odpowiedzi,
6. potrafi odmówić odpowiedzi, gdy nie ma wystarczającej podstawy w dokumentach,
7. zapisuje dane potrzebne do ewaluacji jakości RAG.

Projekt nie ma zastępować urzędu, pracownika administracji ani oficjalnej interpretacji prawa lokalnego. Jest demonstratorem architektury lokalnego AI/RAG oraz metod oceny jakości odpowiedzi.

---

## 2. Zakres case study

- lokalna baza wiedzy z dokumentów gminnych,
- ingestion dokumentów PDF/DOCX/HTML,
- chunking i embedding dokumentów,
- zapis embeddingów w Qdrant,
- pytania użytkowników przez prosty interfejs webowy,
- LangGraph jako graf decyzyjny RAG,
- lokalny model LLM,
- klient kioskowy na Raspberry Pi,
- obsługa 1–3 urządzeń Raspberry Pi,
- logowanie wyników i metryk,
- porównanie wariantów modeli i parametrów retrievalu.

---

## 3. Główna idea

Zamiast klasycznego chatbota, projekt implementuje **kontrolowany RAG**:

1. użytkownik zadaje pytanie,
2. system przepisuje pytanie na zapytanie wyszukiwawcze,
3. retriever pobiera najbardziej pasujące fragmenty dokumentów,
4. system ocenia, czy kontekst jest wystarczający,
5. model generuje odpowiedź wyłącznie na podstawie znalezionych fragmentów,
6. odpowiedź jest sprawdzana pod kątem cytowań i twierdzeń bez źródła,
7. system zapisuje wynik do późniejszej ewaluacji.

Ważnym elementem jest możliwość odpowiedzi:

> Nie znalazłem wystarczającej podstawy w zaindeksowanych dokumentach, aby rzetelnie odpowiedzieć.

W administracji publicznej (i nie tylko) to lepsze niż wygenerowanie ładnej, ale niepopartej odpowiedzi.

---

## 4. Przykładowe pytania

Przykłady pytań użytkowników:

- Jak zgłosić brak odbioru odpadów?
- Ile wynosi opłata za gospodarowanie odpadami komunalnymi?
- Kiedy odbierane są odpady wielkogabarytowe?
- Jak wynająć świetlicę wiejską?
- Jaka uchwała reguluje stawki podatku od nieruchomości?
- Gdzie znajdę formularz deklaracji odpadowej?
- Czy mogę wyciąć drzewo na prywatnej działce?
- Jakie dokumenty są potrzebne do złożenia wniosku?
- Podaj podstawę prawną dla tej odpowiedzi.
- Czy istnieje harmonogram odbioru odpadów na 2028 rok?

Ostatni typ pytania jest ważny, ponieważ pozwala sprawdzać, czy system umie odmówić odpowiedzi, gdy dokument nie istnieje albo nie został zaindeksowany.

---

## 5. Architektura logiczna

```mermaid
flowchart TD
    A[Dokumenty gminne: PDF, DOCX, HTML] --> B[Ingestion]
    B --> C[Czyszczenie i ekstrakcja tekstu]
    C --> D[Chunking]
    D --> E[Embedding]
    E --> F[Qdrant]

    U[Użytkownik na Raspberry Pi] --> G[FastAPI]
    G --> H[LangGraph]
    H --> I[Rewrite query]
    I --> J[Retriever]
    J --> F
    F --> K[Reranking / selekcja kontekstu]
    K --> L{Czy kontekst wystarcza?}
    L -- Nie --> M[Odmowa odpowiedzi]
    L -- Tak --> N[LLM]
    N --> O[Weryfikacja cytowań]
    O --> P[Odpowiedź]
    P --> Q[Logi i metryki]
```

---

## 6. Architektura sprzętowa

```text
             LAN / Ethernet

┌───────────────┐
│ Raspberry Pi 1│──┐
│ Chromium kiosk│  │
└───────────────┘  │
                   │
┌───────────────┐  │      ┌────────────────────────────┐
│ Raspberry Pi 2│──┼────▶│ Serwer GPU Linux + ADA GPU │
│ Chromium kiosk│  │      │                            │
└───────────────┘  │      │ FastAPI                    │
                   │      │ LangGraph                  │
┌───────────────┐  │      │ Qdrant                     │
│ Raspberry Pi 3│──┘      │ llama.cpp / vLLM           │
│ Chromium kiosk│         │ SQLite / PostgreSQL logs   │
└───────────────┘         └────────────────────────────┘
```

### Serwer GPU

Minimalny sensowny wariant:

- Linux, np. Ubuntu 22.04/24.04,
- GPU klasy RTX 4000 Ada 20 GB,
- 64 GB RAM,
- NVMe,
- Docker,
- Python 3.10+.

Wariant wygodniejszy:

- RTX 5000 Ada 32 GB lub mocniejsza,
- 128 GB RAM,
- większy zapas na dłuższy kontekst, większy model i równoległe zapytania.

### Raspberry Pi

- Raspberry Pi 5, najlepiej 4 GB lub 8 GB RAM,
- Raspberry Pi OS 64-bit z desktopem,
- Chromium w trybie kiosk,
- Ethernet zamiast Wi-Fi,
- opcjonalnie ekran dotykowy, mikrofon i głośnik.

---

## 7. Główne komponenty software

| Komponent | Rola |
|---|---|
| FastAPI | API dla klientów RPi i frontend webowy |
| LangGraph | Graf kontrolujący przepływ RAG |
| Qdrant | Wektorowa baza dokumentów |
| llama.cpp | Prosty backend inferencji dla modeli GGUF |
| vLLM | Alternatywny backend inferencji dla mocniejszego serwera |
| Sentence Transformers / EmbeddingGemma | Embedding dokumentów i zapytań |
| PyMuPDF / python-docx / BeautifulSoup | Ekstrakcja tekstu z dokumentów |
| SQLite / PostgreSQL | Logi eksperymentów i odpowiedzi |
| Chromium kiosk | UI na Raspberry Pi |

---

## 8. LangGraph — proponowane węzły

| Węzeł | Opis |
|---|---|
| `classify_intent` | Rozpoznaje typ pytania: procedura, opłata, uchwała, formularz, harmonogram, pytanie spoza zakresu. |
| `rewrite_query` | Przepisuje pytanie na zapytanie wyszukiwawcze. |
| `metadata_filter` | Dobiera filtry po roku, typie dokumentu, kategorii lub jednostce. |
| `retrieve_vector` | Pobiera kandydatów z Qdrant. |
| `retrieve_keyword` | Opcjonalne wyszukiwanie po słowach, numerach uchwał i datach. |
| `merge_rerank` | Scala wyniki i wybiera najlepsze fragmenty. |
| `context_check` | Sprawdza, czy znaleziony kontekst jest wystarczający. |
| `answer_generator` | Generuje odpowiedź z lokalnego LLM. |
| `citation_verifier` | Sprawdza, czy odpowiedź ma źródła i nie zawiera nadmiarowych twierdzeń. |
| `evaluation_logger` | Zapisuje dane potrzebne do metryk. |

---

## 9. Metryki jakości

Projekt powinien mierzyć dwie grupy metryk.

### Metryki retrievalu

| Metryka | Znaczenie |
|---|---|
| Recall@k | Czy w top-k wynikach znalazł się właściwy dokument lub fragment. |
| MRR | Jak wysoko pojawia się pierwszy trafny wynik. |
| nDCG@k | Czy trafniejsze dokumenty są wyżej w rankingu. |
| Context precision | Czy pobrany kontekst jest trafny. |
| Context recall | Czy kontekst zawiera informacje potrzebne do odpowiedzi. |

### Metryki generacji

| Metryka | Znaczenie |
|---|---|
| Faithfulness / groundedness | Czy odpowiedź wynika z kontekstu. |
| Answer relevance | Czy odpowiedź odpowiada na pytanie. |
| Citation accuracy | Czy cytowane źródła wspierają zdania w odpowiedzi. |
| Factual correctness | Czy odpowiedź zgadza się z przygotowaną odpowiedzią referencyjną. |
| Abstention accuracy | Czy system odmawia odpowiedzi, gdy powinien. |
| Completeness | Czy odpowiedź zawiera wszystkie wymagane elementy. |

### Metryki systemowe

| Metryka | Znaczenie |
|---|---|
| End-to-end latency | Całkowity czas odpowiedzi. |
| Time to first token | Czas do rozpoczęcia generowania. |
| Tokens/s | Prędkość modelu. |
| VRAM usage | Zużycie pamięci GPU. |
| Queue time | Czas oczekiwania przy 3 klientach. |
| Energy per answer | Koszt energetyczny odpowiedzi. |

---

## 10. Dane testowe

Rekomendowany zestaw ewaluacyjny:

- 100 pytań prostych,
- 50 pytań wymagających połączenia kilku fragmentów,
- 30 pytań zależnych od daty lub wersji dokumentu,
- 30 pytań, na które system powinien odmówić odpowiedzi,
- 20 pytań podchwytliwych z nieaktualnymi lub błędnymi założeniami.

Przykład rekordu:

```json
{
  "question": "Ile wynosi opłata za odpady komunalne w 2026 roku?",
  "expected_answer": "Stawka wynosi ...",
  "gold_doc_id": "uchwala_odpady_2026",
  "gold_passages": ["paragraf_2", "paragraf_3"],
  "required_fields": ["stawka", "okres", "podstawa"],
  "should_abstain": false
}
```

Przykład negatywny:

```json
{
  "question": "Jaki będzie harmonogram odbioru śmieci w 2028 roku?",
  "expected_answer": "Brak podstawy w aktualnie zaindeksowanych dokumentach.",
  "gold_doc_id": null,
  "should_abstain": true
}
```

---

## 11. Ograniczenia case study

- Dokumenty gminne mogą być niejednolite, źle zeskanowane lub nieaktualne.
- PDF-y z tabelami i skanami mogą wymagać osobnej obróbki OCR.
- Model lokalny może mieć niższą jakość niż duże modele chmurowe.
- Wariant z RTX 4000 Ada 20 GB wymaga kontroli długości kontekstu.
- System nie powinien generować odpowiedzi bez źródeł.
- Projekt nie obejmuje odpowiedzialności prawnej ani produkcyjnego bezpieczeństwa.

---

## 12. Najważniejsza hipoteza projektowa

> Grafowa kontrola przepływu RAG z użyciem LangGraph, walidacji kontekstu i wymuszonej odmowy odpowiedzi zmniejsza liczbę halucynacji oraz twierdzeń bez źródła w lokalnym systemie RAG.

Projekt powinien sprawdzić tę hipotezę przez porównanie:

1. prostego pipeline'u `retrieve → generate`,
2. pipeline'u z LangGraph, `context_check`, `citation_verifier` i `abstain`.

---

## 13. Minimalne demo

Minimalne demo powinno pokazywać:

1. stronę uruchomioną na Raspberry Pi,
2. pytanie użytkownika,
3. wyszukanie fragmentów dokumentów,
4. odpowiedź wygenerowaną przez lokalny model,
5. źródła odpowiedzi,
6. informację o pewności,
7. zapis metryk,
8. przykład odmowy odpowiedzi.

---


## 14. Aktualny stan implementacji

Repozytorium zawiera uruchamialny szkielet MVP: FastAPI i UI kioskowe, kontrolowaną
odmowę przy pustym indeksie, ingestion PDF/DOCX/HTML/TXT, embeddingi i Qdrant,
lokalny backend LLM zgodny z OpenAI API, logi SQLite, eksport CSV/JSONL oraz ewaluację.

Brak wybranej gminy jest stanem obsługiwanym: bez dokumentów endpoint `/api/ask`
nie próbuje odpowiadać merytorycznie. Po dodaniu dokumentów do `data/raw/` można je
zaindeksować bez zmian w kodzie.

### Szybki start

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env      # Windows: Copy-Item .env.example .env
docker compose up -d
python -m app.ingestion
uvicorn app.main:app --reload --port 8080
```

Następnie otwórz `http://127.0.0.1:8080`. Testy uruchamia `pytest`.

### Kolejność uzupełniania danych

1. Wybierz gminę i sprawdź zasady ponownego wykorzystania jej dokumentów publicznych.
2. Umieść wyłącznie dokumenty publiczne, bez danych osobowych, w `data/raw/`.
3. Uzupełnij metadane i zestaw `eval/golden_set.jsonl` na podstawie rzeczywistych źródeł.
4. Uruchom ingestion, ręcznie sprawdź próbkę fragmentów i dopiero wtedy wykonaj ewaluację.

### Docelowy serwer Linux + RTX 4000 Ada 20 GB

Development na Windows pozostaje możliwy, ale konfiguracją docelową jest osobny serwer
Linux. Qdrant i `llama-server` nasłuchują tylko na `127.0.0.1`, natomiast FastAPI na
`0.0.0.0:8080`, dzięki czemu kioski Raspberry Pi nie mają bezpośredniego dostępu do
bazy ani modelu. Instrukcja instalacji, usługi systemd i parametry GPU znajdują się w
[`deploy/README-LINUX.md`](deploy/README-LINUX.md).

---

## 15. Licencja

Kod tego projektu jest udostępniany na licencji MIT. Pełna treść licencji znajduje się
w pliku [`LICENSE`](LICENSE).

Zewnętrzne biblioteki, narzędzia, obrazy kontenerów, modele językowe i modele embeddingowe
nie są objęte licencją MIT tego repozytorium. Każdy z tych komponentów jest udostępniany
na warunkach określonych przez jego autora lub dostawcę. Przed wdrożeniem, publikacją
demonstratora albo wykorzystaniem komercyjnym należy sprawdzić w szczególności licencję
wybranego modelu LLM, modelu embeddingowego oraz zasady wykorzystania dokumentów gminnych.

---

## 16. Obserwowalność i MLOps

Plan wdrożenia Prometheusa, Grafany i MLflow znajduje się w
[`docs/observability/README.PL.md`](docs/observability/README.PL.md). Rozszerzona kolejność realizacji i
kryteria odbioru są opisane w [`ROADMAP.md`](ROADMAP.md).
