import os
import sys
import subprocess
import urllib.request
import zipfile
import tempfile
import shutil
import webbrowser
import tkinter as tk
from tkinter import messagebox

# Percorsi di installazione
BASE_DIR = os.path.join(os.environ['LOCALAPPDATA'], 'AI_Automation_Deps')
POPLER_DIR = os.path.join(BASE_DIR, 'poppler', 'Library', 'bin')
TESSERACT_DIR = os.path.join(os.environ['PROGRAMFILES'], 'Tesseract-OCR')
TESSERACT_EXE = os.path.join(TESSERACT_DIR, 'tesseract.exe')

# URL ufficiali (aggiornati)
POPLER_URL = "https://github.com/oschwartz10612/poppler-windows/releases/download/v24.08.0-0/Release-24.08.0-0.zip"
TESSERACT_DOWNLOAD_PAGE = "https://github.com/UB-Mannheim/tesseract/wiki"

def check_and_install_deps(progress_callback=None):
    """Controlla e installa Poppler automaticamente. Per Tesseract, guida l'utente."""
    
    # 1. CONTROLLO E INSTALLAZIONE POPPLER (automatica)
    if not os.path.exists(os.path.join(POPLER_DIR, 'pdfinfo.exe')):
        if progress_callback: progress_callback("Download e installazione Poppler in corso...")
        os.makedirs(BASE_DIR, exist_ok=True)
        
        try:
            zip_path = os.path.join(tempfile.gettempdir(), 'poppler.zip')
            urllib.request.urlretrieve(POPLER_URL, zip_path)
            
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(os.path.join(BASE_DIR, 'poppler_temp'))
                
            extracted_folder = os.path.join(BASE_DIR, 'poppler_temp', os.listdir(os.path.join(BASE_DIR, 'poppler_temp'))[0])
            shutil.move(extracted_folder, os.path.join(BASE_DIR, 'poppler'))
            shutil.rmtree(os.path.join(BASE_DIR, 'poppler_temp'))
            os.remove(zip_path)
            if progress_callback: progress_callback("Poppler installato.")
        except Exception as e:
            if progress_callback: progress_callback(f"ERRORE Poppler: {e}")
            return None, None
    else:
        if progress_callback: progress_callback("Poppler già presente.")

    # 2. CONTROLLO TESSERACT (guida l'utente all'installazione manuale)
    if not os.path.exists(TESSERACT_EXE):
        if progress_callback: progress_callback("Tesseract NON trovato. Apertura pagina download...")
        # Apri il browser con la pagina ufficiale di download
        webbrowser.open(TESSERACT_DOWNLOAD_PAGE)
        
        # Mostra un messaggio all'utente
        msg = (
            "Tesseract OCR non è installato sul tuo sistema.\n\n"
            "Si è aperta la pagina ufficiale di download nel browser.\n\n"
            "ISTRUZIONI:\n"
            "1. Scarica l'installer 'tesseract-ocr-w64-setup-*.exe'\n"
            "2. Esegui l'installer come Amministratore\n"
            "3. Durante l'installazione, SPUNTA 'Additional language data' e seleziona 'Italian'\n"
            "4. Installa nel percorso predefinito: C:\\Program Files\\Tesseract-OCR\n"
            "5. Quando hai finito, clicca OK qui sotto per verificare.\n\n"
            "NOTA: Se hai già installato Tesseract in un percorso diverso, "
            "clicca Annulla e modifica manualmente la variabile TESSERACT_DIR nel codice."
        )
        
        # Usa tkinter per mostrare il messaggio (non bloccante)
        root = tk.Tk()
        root.withdraw()  # Nasconde la finestra principale
        result = messagebox.askokcancel("Installazione Tesseract Richiesta", msg)
        root.destroy()
        
        if not result:
            if progress_callback: progress_callback("Installazione Tesseract annullata dall'utente.")
            return POPLER_DIR, None
        
        # Verifica di nuovo dopo che l'utente ha installato
        if not os.path.exists(TESSERACT_EXE):
            if progress_callback: progress_callback("ERRORE: Tesseract non trovato nel percorso atteso. Reinstalla e riprova.")
            return POPLER_DIR, None
        
        if progress_callback: progress_callback("Tesseract verificato con successo.")
    else:
        if progress_callback: progress_callback("Tesseract già presente.")

    return POPLER_DIR, TESSERACT_EXE