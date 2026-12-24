import ollama
import pdfplumber
import json
import os
import shutil
import urllib.request
from pdf2image import convert_from_path
import pytesseract

# CONFIGURAZIONE PERCORSO TESSERACT (Modifica se lo hai installato altrove)
# Di solito è: C:\\Program Files\\Tesseract-OCR\\tesseract.exe
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# 1. CONFIGURAZIONE
PERCORSO_PDF_INPUT = "./documenti_da_processare/"
PERCORSO_PDF_OUTPUT = "./archivio_ordinato/"
MODELLO_LLM = "qwen2.5:7b" # Assicurati di averlo scaricato: ollama pull qwen2.5:7b

# 2. IL NUOVO PROMPT DI SISTEMA (Aggressivo e Specifico)
PROMPT_SISTEMA = """
Sei un esperto classificatore e estrattore di dati da documenti aziendali.
Analizza il testo fornito e restituisci ESCLUSIVAMENTE un oggetto JSON valido con queste chiavi:
- "tipo_documento": Una categoria breve e chiara (es. 'Fattura', 'Bolletta', 'Contratto', 'Denuncia', 'Curriculum', 'Busta Paga', 'Incarichi', 'Preventivo', 'Ordine', 'Comunicazione Interna', 'Altro'). Sii specifico.
- "mittente": Il nome dell'azienda, dell'ente o della persona che ha emesso il documento. Se non chiaro, metti "Sconosciuto".
- "importo": Il valore numerico principale (es. totale fattura, importo bolletta, stipendio netto). Se non è un documento finanziario, metti 0.0.
- "data": La data principale del documento in formato AAAA-MM-GG. Se non trovata, metti null.

REGOLE DI CLASSIFICAZIONE (parole chiave indicative):
- 'Fattura': contiene "fattura", "partita IVA", "imponibile", "IVA"
- 'Bolletta': contiene "utenza", "kWh", "mc gas", "fornitore energia", "ENEL", "HERA", "A2A", "bolletta"
- 'Contratto': contiene "contratto", "clausole", "parti contraenti", "durata del contratto"
- 'Denuncia': contiene "denuncia", "querela", "sinistro", "carabinieri", "polizia", "verbale"
- 'Curriculum': contiene "curriculum", "esperienza lavorativa", "istruzione", "competenze"
- 'Busta Paga': contiene "cedolino", "stipendio", "IRPEF", "trattenute", "datore di lavoro", "INPS"
- 'Incarichi': contiene "incarico", "assegnazione", "responsabile", "delega", "mansioni"
- 'Preventivo': contiene "preventivo", "offerta", "prezzo unitario", "totale offerta"
- 'Ordine': contiene "ordine", "codice articolo", "quantità", "conferma ordine"

Se il documento non rientra in nessuna di queste categorie, usa una categoria descrittiva appropriata (es. 'Report', 'Comunicazione', 'Documento Tecnico').
Restituisci SOLO il JSON. Niente markdown, niente spiegazioni.
"""
def get_telegram_credentials():
    """Legge le credenziali Telegram dal config.json generato dal Wizard."""
    try:
        # Assumiamo che config.json sia nella stessa cartella o nel percorso utente
        # Adatta il percorso se il tuo Wizard lo salva altrove
        config_path = os.path.join(os.getcwd(), 'config.json')
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        token = config.get('telegram_token')
        chat_id = config.get('telegram_chat_id')
        
        if not token or not chat_id:
            return None, None
        return token, chat_id
    except Exception:
        return None, None
    
def estrai_testo_da_pdf(percorso_file):
    """Estrae il testo da un PDF, usando OCR come fallback se è una scansione."""
    testo = ""
    
    # TENTATIVO 1: Lettura diretta (veloce, per PDF nativi)
    try:
        with pdfplumber.open(percorso_file) as pdf:
            for pagina in pdf.pages:
                testo += pagina.extract_text() + "\n"
    except Exception as e:
        log_callback(f"[-] Errore pdfplumber: {e}")

    # CONTROLLO: Se il testo è troppo corto, probabilmente è una scansione
    if len(testo.strip()) < 50:
        log_callback("[*] Testo insufficiente rilevato. Attivazione fallback OCR...")
        testo_ocr = ""
        try:
            # PERCORSO DI POPPLER (Modificalo se hai estratto Poppler altrove)
            PERCORSO_POPPLER = r"C:\poppler\Library\bin"
            
            # Converte il PDF in immagini usando Poppler
            immagini = convert_from_path(percorso_file, poppler_path=PERCORSO_POPPLER)
            
            for i, immagine in enumerate(immagini):
                # Esegue l'OCR sull'immagine
                testo_pagina = pytesseract.image_to_string(immagine, lang='ita')
                testo_ocr += testo_pagina + "\n"
            testo = testo_ocr
        except Exception as e:
            return f"ERRORE CRITICO OCR: {e}"
            
    return testo

def analizza_con_llm(testo):
    """Invia il testo a Ollama e forza la risposta JSON."""
    try:
        risposta = ollama.chat(model=MODELLO_LLM, messages=[
            {'role': 'system', 'content': PROMPT_SISTEMA},
            {'role': 'user', 'content': testo}
        ])
        contenuto = risposta['message']['content'].strip()
        
        # Pulizia robusta per rimuovere eventuali markdown residui
        if contenuto.startswith("```json"):
            contenuto = contenuto[7:]
        if contenuto.startswith("```"):
            contenuto = contenuto[3:]
        if contenuto.endswith("```"):
            contenuto = contenuto[:-3]
        
        return json.loads(contenuto.strip())
    except json.JSONDecodeError:
        return {"errore": "LLM non ha restituito JSON valido", "raw": contenuto}
    except Exception as e:
        return {"errore": str(e)}
    
def processa_file(percorso_file, log_callback=print):
    """Processa un singolo file PDF: estrae testo, analizza con LLM, sposta nella cartella finale."""
    log_callback(f"\n[+] Analisi in corso: {os.path.basename(percorso_file)}")
    
    # 1. Estrai il testo
    testo = estrai_testo_da_pdf(percorso_file)
    if testo.startswith("Errore") or testo.startswith("ERRORE"):
        log_callback(testo)
        return
    
    log_callback(f"[*] DEBUG TESTO ESTRATTO (primi 300 caratteri):\n{testo[:300].replace(chr(10), ' ')}...")
    
    # 2. Analizza con LLM
    log_callback("[*] Interrogazione LLM Locale...")
    dati_estratti = analizza_con_llm(testo)
    log_callback(f"[✓] Dati estratti: {dati_estratti}")
    
    # 3. Archivia (sposta il file in base al tipo)
    # Prendi il tipo dall'LLM, puliscilo, e usalo per creare la cartella
    tipo_raw = dati_estratti.get("tipo_documento", "Altro")
    if not tipo_raw or tipo_raw == "null" or tipo_raw.strip() == "":
        tipo_raw = "Altro"

    # Pulizia: rimuovi caratteri speciali che potrebbero rompere il percorso
    tipo = "".join(c for c in tipo_raw if c.isalnum() or c in (' ', '_', '-')).strip()
    tipo = tipo.replace(" ", "_")
    
    # Usa la cartella di destinazione dal config.json se esiste, altrimenti usa il default
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        PERCORSO_PDF_OUTPUT = config.get('destination_folder', './archivio_ordinato/')
    except:
        PERCORSO_PDF_OUTPUT = './archivio_ordinato/'
    
    cartella_destinazione = os.path.join(PERCORSO_PDF_OUTPUT, tipo)
    os.makedirs(cartella_destinazione, exist_ok=True)
    
    # Sposta il file
    nome_file = os.path.basename(percorso_file)
    destinazione_finale = os.path.join(cartella_destinazione, nome_file)
    shutil.move(percorso_file, destinazione_finale)
    log_callback(f"[✓] File spostato in: {cartella_destinazione}")

def invia_report_telegram(dati, nome_file, cartella_finale, log_callback=print):
    """Invia un messaggio formattato su Telegram."""
    
    # Recupera le credenziali dinamiche
    token, chat_id = get_telegram_credentials()
    
    if not token or not chat_id:
        log_callback("[AVVISO] Credenziali Telegram non configurate. Report non inviato.")
        return

    # Costruiamo il messaggio
    tipo = dati.get("tipo_documento", "Sconosciuto")
    mittente = dati.get("mittente", "Sconosciuto")
    importo = dati.get("importo", 0.0)
    data_doc = dati.get("data", "N/D")

    messaggio = (
        f"🤖 <b>Nuovo Documento Processato</b>\n\n"
        f"📄 <b>Tipo:</b> {tipo}\n"
        f"👤 <b>Mittente:</b> {mittente}\n"
        f"💰 <b>Importo:</b> {importo}\n"
        f"📅 <b>Data:</b> {data_doc}\n"
        f"📁 <b>File:</b> {nome_file}\n"
        f"📂 <b>Archiviato in:</b> {cartella_finale}"
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": messaggio,
        "parse_mode": "HTML"
    
    # Dati del payload
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": messaggio,
        "parse_mode": "HTML"
    }
    
    try:
        # Convertiamo in JSON e inviamo
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req, timeout=5)
        log_callback(f"[✓] Report inviato a Telegram.")
    except Exception as e:
        log_callback(f"[ERRORE] Impossibile inviare report Telegram: {e}")

def main(log_callback=print):
    log_callback("--- AVVIO MOTORE DI AUTOMAZIONE ---")
    os.makedirs(PERCORSO_PDF_INPUT, exist_ok=True)
    os.makedirs(PERCORSO_PDF_OUTPUT, exist_ok=True)

    for file_name in os.listdir(PERCORSO_PDF_INPUT):
        if file_name.endswith(".pdf"):
            percorso_completo = os.path.join(PERCORSO_PDF_INPUT, file_name)
            log_callback(f"\n[+] Analisi in corso: {file_name}")
            
            # 1. Estrai
            testo = estrai_testo_da_pdf(percorso_completo)
            if testo.startswith("Errore"):
                log_callback(testo)
                continue
                
            # DEBUG: Mostriamo cosa vede davvero l'IA
            log_callback(f"[*] DEBUG TESTO ESTRATTO (primi 300 caratteri):\n{testo[:300].replace(chr(10), ' ')}...")
            
            # 2. Analizza
            log_callback("[*] Interrogazione LLM Locale...")
            dati_estratti = analizza_con_llm(testo)
            log_callback(f"[✓] Dati estratti: {dati_estratti}")
            
            # 3. Archivia
            tipo = dati_estratti.get("tipo_documento", "Altro").replace(" ", "_")
            # Gestione del caso in cui il tipo è None o vuoto
            if not tipo or tipo == "null":
                tipo = "Altro"
                
            cartella_destinazione = os.path.join(PERCORSO_PDF_OUTPUT, tipo)
            os.makedirs(cartella_destinazione, exist_ok=True)
            
            shutil.move(percorso_completo, os.path.join(cartella_destinazione, file_name))
            log_callback(f"[✓] File spostato in: {cartella_destinazione}")

if __name__ == "__main__":
    main()