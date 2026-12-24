# 🤖 Local AI Document Automation Engine

[![Release](https://img.shields.io/github/v/release/Luca-Automation/local-ai-document-automation?label=Latest%20Release)](https://github.com/Luca-Automation/local-ai-document-automation/releases/tag/v1.0.0)

Un motore di automazione documentale progettato per le PMI che necessitano di elaborare dati sensibili mantenendo la conformità GDPR al 100%.
Il sistema legge, classifica ed estrae dati da documenti non strutturati (PDF, scansioni) utilizzando Large Language Models (LLM) eseguiti interamente in locale (On-Premise). Nessun dato viene mai inviato a server cloud esterni.

🎯 Caso d'Uso (Business Value)

Le aziende ricevono quotidianamente decine di documenti (fatture, contratti, denunce, buste paga). L'inserimento manuale è lento, costoso e soggetto a errori. 
Questo sistema:
Monitora una cartella o una casella email.

Riconosce il tipo di documento (anche se è una scansione/image-only tramite OCR).

Estrae metadati chiave (Mittente, Importo, Data).

Archivia automaticamente il file nella cartella corretta.

Invia un report strutturato via Telegram.

🛠️ Stack Tecnologico

Linguaggio: Python 3.10+

AI Engine: Ollama (Llama-3 / Qwen-2.5) - 100% Local & Private

OCR Engine: Tesseract + Poppler (Per scansioni e immagini)

Alerting: Telegram Bot API

🚀 Installazione e Setup

(Istruzioni brevi per mostrare che sai documentare)
1) Installare Ollama e scaricare il modello: ollama pull qwen2.5:7b
2) Installare Tesseract OCR e Poppler per Windows/Linux.
3) Installare le dipendenze Python:

   pip install -r requirements.txt

4) Eseguire lo script:
   
   python src/motore_automazione.py

## 🧭 Primo avvio (Setup Wizard)

Al primo lancio il programma ti guida in 4 passi:

1. **Ambiente** — verifica/scarica le dipendenze OCR (Poppler) e controlla Tesseract.
2. **Email** — configurazione IMAP con test di connessione immediato (usa una *App Password*, non la password normale).
3. **Cartella** — selezione della destinazione di archiviazione.
4. **Notifiche Telegram** (opzionale) — collegamento del bot per ricevere report in tempo reale.

---

## 📲 Configurazione Telegram (Step 4 del Wizard)

Questa funzione è **opzionale**: se salti lo step, il sistema funziona comunque e archivia i documenti, semplicemente senza inviarti il report sul telefono.

### A. Crea il tuo Bot (2 minuti)

1. Apri Telegram e cerca **@BotFather** (è il bot ufficiale di Telegram).
2. Invia il comando `/newbot`.
3. Dai un **nome** visualizzato (es. `Luca Automation Bot`) e uno **username** che deve terminare con `bot` (es. `luca_doc_automation_bot`).
4. BotFather ti risponderà con un **HTTP API Token**, una stringa lunga tipo:
      👉 **Copia questo token.** È la chiave che autorizza il tuo programma a scrivere sul tuo bot.

### B. Ottieni il tuo Chat ID

1. Cerca su Telegram il **tuo nuovo bot** (quello che hai appena creato) e premi **Start**.
   *(Senza questo passaggio, il bot non può scriverti: Telegram blocca i messaggi verso chat non inizializzate.)*
2. Invia un qualsiasi messaggio al bot (es. `ciao`).
3. Apri il browser e vai a questo URL, sostituendo `IL_TUO_TOKEN` con quello del punto A:
4. Nel JSON che appare, cerca il campo `"chat"` e copia il numero dopo `"id":` (es. `123456789`).
   👉 **Questo è il tuo Chat ID.**

### C. Inserisci i dati nel Wizard

Torna al programma. Nello **Step 4** del Setup Wizard, incolla:
- **Bot Token** → il token del punto A
- **Chat ID** → il numero del punto B

Clicca **"TESTA NOTIFICA"**. Se tutto è corretto, riceverai sul telefono un messaggio di prova dal bot. ✅

### D. Cosa ricevi dopo

Ogni documento processato genera un messaggio Telegram con:
- Tipo documento (Fattura, Bolletta, ecc.)
- Mittente
- Importo (se presente)
- Data
- Cartella di archiviazione

### 🔒 Privacy

Il token e il Chat ID sono salvati **solo nel tuo `config.json` locale**. Non vengono mai trasmessi a server esterni. Il traffico Telegram usa l'API pubblica di Telegram (HTTPS), quindi il contenuto del messaggio viaggia cifrato, ma **i PDF non vengono mai inviati**: solo i metadati estratti.

Sicurezza e Privacy
Questo progetto è stato architettato con il principio Zero-Cloud. Tutti i modelli AI girano sull'hardware locale del cliente. Ideale per studi legali, medici, commercialisti e aziende manifatturiere che gestiscono dati sensibili.
