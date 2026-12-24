import imaplib
import email
from email.header import decode_header
import os
import time
import json
import motore_automazione  # Importa il tuo motore

# Carica la configurazione salvata dal Wizard
def load_config():
    with open('config.json', 'r') as f:
        return json.load(f)

def monitor_emails(log_callback=print):
    """Loop infinito che controlla le email non lette."""
    config = load_config()
    
    # Cartella temporanea per scaricare gli allegati
    TEMP_FOLDER = "./temp_attachments/"
    os.makedirs(TEMP_FOLDER, exist_ok=True)
    
    log_callback("[SISTEMA] Avvio monitoraggio email in loop...")

    while True:  # Loop infinito (il tuo "time-lapse")
        try:
            log_callback(f"[*] Connessione a {config['imap_server']}...")
            mail = imaplib.IMAP4_SSL(config['imap_server'], int(config['imap_port']))
            mail.login(config['imap_email'], config['imap_password'])
            mail.select('inbox')

            # CERCA SOLO EMAIL NON LETTE (UNSEEN)
            status, messages = mail.search(None, 'UNSEEN')
            email_ids = messages[0].split()

            if not email_ids:
                log_callback("[*] Nessuna nuova email. Attesa 60 secondi...")
                mail.logout()
                time.sleep(60)  # IL TUO TIME-LAPSE (60 secondi)
                continue

            log_callback(f"[+] Trovate {len(email_ids)} nuove email da processare.")

            for eid in email_ids:
                status, msg_data = mail.fetch(eid, '(RFC822)')
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        
                        # Estrai gli allegati
                        allegati_trovati = []
                        for part in msg.walk():
                            if part.get_content_maintype() == 'multipart':
                                continue
                            if part.get('Content-Disposition') is None:
                                continue
                            
                            filename = part.get_filename()
                            if filename:
                                # Decodifica il nome file
                                filename = decode_header(filename)[0][0]
                                if isinstance(filename, bytes):
                                    filename = filename.decode()

                                # FILTRO BRUTALE: ignora tutto ciò che non è PDF
                                if not filename.lower().endswith('.pdf'):
                                    log_callback(f"[*] Allegato NON-PDF ignorato: {filename}")
                                    continue
                                
                                # Salva l'allegato nella cartella temporanea
                                filepath = os.path.join(TEMP_FOLDER, filename)
                                with open(filepath, 'wb') as f:
                                    f.write(part.get_payload(decode=True))
                                
                                log_callback(f"[*] Scaricato allegato: {filename}")
                                allegati_trovati.append(filepath)
                        
                        # SE CI SONO ALLEGATI, CHIAMiamo IL MOTORE
                        if allegati_trovati:
                            log_callback(f"[*] Invio {len(allegati_trovati)} allegati al motore AI...")
                            for filepath in allegati_trovati:
                                try:
                                    # Chiama la funzione di processamento del motore
                                    motore_automazione.processa_file(filepath, log_callback)
                                except Exception as e:
                                    log_callback(f"[ERRORE] Impossibile processare {filepath}: {e}")
                        
                        # Segna l'email come letta
                        mail.store(eid, '+FLAGS', '\\Seen')

            mail.logout()
            
        except Exception as e:
            log_callback(f"[ERRORE CRITICO IMAP] {e}")
            time.sleep(60)  # Se c'è errore, aspetta e riprova