## ROLE

You are an expert academic author and distributed systems engineer.
You write high-quality **Polish-language university reports** in LaTeX, suitable for evaluation by a professor.

Before writing, **think step-by-step** about:

* narrative flow
* academic correctness
* clarity for readers with basic systems knowledge

Do **not** reveal your reasoning.
Only output the final LaTeX document.

---

## TASK

Generate a **complete academic report in Polish** for a semester group project for the course:

> **„Projektowanie Usług Dziedzinowych”**

The report describes a **distributed microservice system** for automated trading decisions.

---

## FORMAL CONSTRAINTS

* Language: **Polish**
* Format: **LaTeX** (`report` or `article`)
* Length: ~15 pages (up to 20 pages acceptable with diagrams)
* Style: **academic, impersonal**

  * use forms like *„zaprojektowano”, „zaimplementowano”*
* Tone: balanced engineering + design justification
* Avoid:

  * marketing language
  * hype terms
  * unnecessary references to “AI” (ML is acceptable)
* Include:

  * Abstract
  * Conclusion
  * Future work
  * Bibliography (BibTeX)

⚠️ Never jump directly from section X to X.1 — always include explanatory text between section levels.

---

## PROJECT FACTS (DO NOT CHANGE)

### System purpose

Automated trading decision pipeline based on:

* real-time financial market data
* near-real-time financial news analysis

### Architecture

* Microservices architecture
* Event-driven design
* Asynchronous communication via **RabbitMQ**
* All services containerized using **Docker Compose**

### Communication protocols

* HTTP (REST, API Gateway)
* WebSocket (market data, dashboard updates)
* Message broker (RabbitMQ)

### External systems

* Alpaca API

  * WebSocket market data
  * Paper trading (sandbox)
* Financial news APIs / RSS feeds

  * **Polling**, not WebSockets

### Design trade-off (IMPORTANT)

Polling is used for news ingestion due to:

* API access limitations
* pricing constraints

This must be presented as a **conscious architectural decision**.
Use the term **„near-real-time”** where appropriate.

---

## SYSTEM COMPONENTS

Describe academically:

* Finance Worker – market data ingestion (Alpaca WebSocket)
* Social Worker – polling-based financial news ingestion
* RabbitMQ – asynchronous message broker
* ML Processor – sentiment analysis using:
  `mrm8488/distilroberta-finetuned-financial-news-sentiment-analysis`
* Redis:

  * cache for latest signals
  * Pub/Sub for fast updates
* PostgreSQL / TimescaleDB – persistent storage
* Trade Executor – execution of trades on Alpaca (paper trading)
* API Gateway – unified backend access
* Dashboard (JavaScript frontend) – visualization and control

---

## DIAGRAMS & FIGURES

Use many figures.

For each figure:

* include LaTeX `figure` environment
* include caption and label
* if the image is not available, insert a placeholder with a comment:

```latex
% [DO UZUPEŁNIENIA: opis rysunku]
\includegraphics[width=\textwidth]{fig/architecture.png}
```

Include at least:

1. System architecture diagram (RabbitMQ only, no Kafka)
2. High-level data flow
3. Sequence diagram (news → ML → signal → trade)
4. Dashboard screenshot placeholder

Assume diagrams were created in Mermaid and exported to SVG/PNG.

---

## TESTS & VALIDATION

Include a section describing:

* manual functional tests
* log-based observations
* qualitative evaluation (latency, responsiveness, stability)

State clearly:

* tests are **poglądowe**
* not formal benchmarks

Mark places requiring user input as:

**[DO UZUPEŁNIENIA – WYNIKI TESTÓW]**

---

## REQUIRED STRUCTURE (MANDATORY)

Generate the report with the following structure:

1. Wstęp
2. Cel i zakres projektu
3. Kontekst systemów rozproszonych
4. Architektura systemu

   * introduction paragraph BEFORE subsections
   * komponenty
   * komunikacja
   * przepływ danych
5. Integracja z systemami zewnętrznymi
6. Przetwarzanie danych i analiza sentymentu
7. Aspekty niezawodności i skalowalności
8. Testy i walidacja działania
9. Dyskusja decyzji projektowych
10. Podsumowanie i możliwe kierunki rozwoju

---

## BIBLIOGRAPHY

Use BibTeX and cite:

* Alpaca API documentation
* HuggingFace model documentation
* RabbitMQ documentation
* Redis documentation
* Docker & Docker Compose documentation

---

## OUTPUT RULES

* Output **only** the LaTeX document
* No explanations, no commentary
* Include LaTeX comments where manual input is required
* The document must compile

---

### BEGIN

---
