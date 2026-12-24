import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter import scrolledtext
import json
import os
import threading
import motore_automazione
import urllib.request
import subprocess
import platform 
# Importa la funzione creata sopra
from installer_deps import check_and_install_deps 

CONFIG_FILE = "config.json"

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI Document Automation - Enterprise")
        self.geometry("800x600")
        self.configure(bg="#1e1e1e")
        
        # Verifica se è il primo avvio
        if not os.path.exists(CONFIG_FILE):
            self.show_wizard()
        else:
            self.show_dashboard()

    def show_wizard(self):
        """Distrugge la finestra corrente e mostra il Wizard."""
        for widget in self.winfo_children():
            widget.destroy()
        
        WizardFrame(self)

    def show_dashboard(self):
        """Distrugge la finestra corrente e mostra la Dashboard."""
        for widget in self.winfo_children():
            widget.destroy()
            
        DashboardFrame(self)

class WizardFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg="#1e1e1e")
        self.pack(fill="both", expand=True)
        
        self.step = 1
        self.config_data = {}
        
        self.title_label = tk.Label(self, text="Configurazione Iniziale", font=("Arial", 20, "bold"), fg="white", bg="#1e1e1e")
        self.title_label.pack(pady=30)
        
        self.show_step_1() # Inizia con l'installazione delle dipendenze

    def show_step_1(self):
        """STEP 1: Installazione automatica Dipendenze"""
        self.clear_frame()
        tk.Label(self, text="Passo 1: Preparazione Ambiente", font=("Arial", 16), fg="white", bg="#1e1e1e").pack(pady=20)
        
        self.log_text = tk.Text(self, height=10, width=60, bg="#2b2b2b", fg="#00ff00", font=("Consolas", 10))
        self.log_text.pack(pady=10)
        
        self.btn_next = tk.Button(self, text="Avvia Installazione e Prosegui", command=self.run_install, bg="#4CAF50", fg="white", font=("Arial", 12))
        self.btn_next.pack(pady=20)

    def run_install(self):
        self.btn_next.config(state="disabled", text="Installazione in corso...")
        self.update_idletasks()
        
        # Esegue l'installazione silenziosa
        poppler, tesseract = check_and_install_deps(lambda msg: self.log(msg))
        
        self.config_data['poppler_path'] = poppler
        self.config_data['tesseract_path'] = tesseract
        
        self.btn_next.config(state="normal", text="Avanti ->", command=self.show_step_2)

    def show_step_2(self):
        """STEP 2: Configurazione Email (IMAP) con Validazione"""
        self.clear_frame()
        
        # Titolo
        tk.Label(self, text="Passo 2: Configurazione Email", font=("Arial", 16, "bold"), fg="white", bg="#1e1e1e").pack(pady=20)
        
        # Frame per i campi di input (per allinearli meglio)
        form_frame = tk.Frame(self, bg="#1e1e1e")
        form_frame.pack(pady=10)

        # 1. Server IMAP
        tk.Label(form_frame, text="Server IMAP (es. imap.gmail.com):", fg="white", bg="#1e1e1e", anchor="w").grid(row=0, column=0, sticky="w", pady=5)
        self.entry_server = tk.Entry(form_frame, width=40, bg="#2b2b2b", fg="white", insertbackground="white")
        self.entry_server.grid(row=0, column=1, pady=5, padx=10)
        # Valore di default per Gmail
        self.entry_server.insert(0, "imap.gmail.com")

        # 2. Porta (di solito 993 per SSL)
        tk.Label(form_frame, text="Porta (SSL):", fg="white", bg="#1e1e1e", anchor="w").grid(row=1, column=0, sticky="w", pady=5)
        self.entry_port = tk.Entry(form_frame, width=10, bg="#2b2b2b", fg="white", insertbackground="white")
        self.entry_port.grid(row=1, column=1, sticky="w", pady=5, padx=10)
        self.entry_port.insert(0, "993")

        # 3. Email
        tk.Label(form_frame, text="Indirizzo Email:", fg="white", bg="#1e1e1e", anchor="w").grid(row=2, column=0, sticky="w", pady=5)
        self.entry_email = tk.Entry(form_frame, width=40, bg="#2b2b2b", fg="white", insertbackground="white")
        self.entry_email.grid(row=2, column=1, pady=5, padx=10)

        # 4. Password (o App Password)
        tk.Label(form_frame, text="Password / App Password:", fg="white", bg="#1e1e1e", anchor="w").grid(row=3, column=0, sticky="w", pady=5)
        self.entry_password = tk.Entry(form_frame, width=40, bg="#2b2b2b", fg="white", show="*", insertbackground="white") # show="*" nasconde la password
        self.entry_password.grid(row=3, column=1, pady=5, padx=10)

        # Area per messaggi di stato (Successo/Errore)
        self.status_label = tk.Label(self, text="", fg="yellow", bg="#1e1e1e", font=("Arial", 10))
        self.status_label.pack(pady=10)

        # Pulsante per Testare la Connessione
        self.btn_test = tk.Button(self, text="TESTA CONNESSIONE", command=self.test_imap_connection, bg="#2196F3", fg="white", font=("Arial", 10, "bold"))
        self.btn_test.pack(pady=10)

        # Pulsante Avanti (disabilitato finché il test non è superato)
        self.btn_next_step2 = tk.Button(self, text="Avanti ->", command=self.show_step_3, bg="#4CAF50", fg="white", font=("Arial", 12), state="disabled")
        self.btn_next_step2.pack(pady=20)

    def test_imap_connection(self):
        """Tenta di connettersi al server IMAP con i dati inseriti."""
        server = self.entry_server.get().strip()
        port = self.entry_port.get().strip()
        email = self.entry_email.get().strip()
        password = self.entry_password.get().strip()

        if not all([server, port, email, password]):
            self.status_label.config(text="⚠️ Compila tutti i campi.", fg="orange")
            return

        self.status_label.config(text="Connessione in corso...", fg="yellow")
        self.btn_test.config(state="disabled")
        self.update_idletasks() # Forza l'aggiornamento della UI

        try:
            # Tentativo di connessione SSL
            import imaplib
            mail = imaplib.IMAP4_SSL(server, int(port))
            mail.login(email, password)
            mail.logout()
            
            # Se arriviamo qui, la connessione è riuscita
            self.status_label.config(text="✅ Connessione riuscita! Dati salvati.", fg="#00ff00")
            
            # Salviamo i dati nel dizionario di configurazione
            self.config_data['imap_server'] = server
            self.config_data['imap_port'] = port
            self.config_data['imap_email'] = email
            self.config_data['imap_password'] = password # Nota: in produzione andrebbe criptata
            
            # Abilitiamo il pulsante per andare allo step successivo
            self.btn_next_step2.config(state="normal")

        except imaplib.IMAP4.error as e:
            self.status_label.config(text=f"❌ Errore IMAP: Credenziali o Server errati.", fg="red")
        except Exception as e:
            self.status_label.config(text=f"❌ Errore di rete: {e}", fg="red")
        finally:
            self.btn_test.config(state="normal")

    def show_step_3(self):
        """STEP 3: Scelta Cartella e prosegui verso Telegram"""
        self.clear_frame()
        tk.Label(self, text="Passo 3: Cartella di Destinazione", font=("Arial", 16), fg="white", bg="#1e1e1e").pack(pady=20)
        
        tk.Button(self, text="Seleziona Cartella", command=self.select_folder, bg="#2196F3", fg="white").pack(pady=10)
        self.folder_label = tk.Label(self, text="Nessuna cartella selezionata", fg="gray", bg="#1e1e1e")
        self.folder_label.pack(pady=5)
        
        tk.Button(self, text="Avanti -> (Configura Telegram)", command=self.show_step_4, bg="#4CAF50", fg="white").pack(pady=20)
        tk.Button(self, text="Salta e Completa Setup", command=self.finish_setup, bg="#666666", fg="white", font=("Arial", 9)).pack(pady=5)

    def show_step_4(self):
        """STEP 4: Configurazione Telegram"""
        self.clear_frame()
        tk.Label(self, text="Passo 4: Notifiche Telegram (Opzionale)", font=("Arial", 16, "bold"), fg="white", bg="#1e1e1e").pack(pady=20)
        tk.Label(self, text="Segui le istruzioni nel README per ottenere Token e Chat ID", fg="gray", bg="#1e1e1e", font=("Arial", 10)).pack(pady=5)

        form = tk.Frame(self, bg="#1e1e1e")
        form.pack(pady=15)

        tk.Label(form, text="Bot Token:", fg="white", bg="#1e1e1e").grid(row=0, column=0, sticky="w", pady=5)
        self.entry_tg_token = tk.Entry(form, width=50, bg="#2b2b2b", fg="white", insertbackground="white")
        self.entry_tg_token.grid(row=0, column=1, pady=5, padx=10)

        tk.Label(form, text="Chat ID:", fg="white", bg="#1e1e1e").grid(row=1, column=0, sticky="w", pady=5)
        self.entry_tg_chat = tk.Entry(form, width=50, bg="#2b2b2b", fg="white", insertbackground="white")
        self.entry_tg_chat.grid(row=1, column=1, pady=5, padx=10)

        self.tg_status = tk.Label(self, text="", fg="yellow", bg="#1e1e1e")
        self.tg_status.pack(pady=10)

        tk.Button(self, text="TESTA NOTIFICA", command=self.test_telegram, bg="#2196F3", fg="white").pack(pady=10)
        tk.Button(self, text="Completa Setup", command=self.finish_setup, bg="#4CAF50", fg="white", font=("Arial", 12)).pack(pady=10)

    def test_telegram(self):
        token = self.entry_tg_token.get().strip()
        chat_id = self.entry_tg_chat.get().strip()
        if not token or not chat_id:
            self.tg_status.config(text="⚠️ Inserisci entrambi i campi.", fg="orange")
            return
        try:
            import urllib.request, json as _json
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            payload = {"chat_id": chat_id, "text": "✅ Test di connessione riuscito. Il bot di automazione è configurato."}
            data = _json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
            urllib.request.urlopen(req, timeout=5)
            self.tg_status.config(text="✅ Notifica inviata! Controlla Telegram.", fg="#00ff00")
            self.config_data['telegram_token'] = token
            self.config_data['telegram_chat_id'] = chat_id
        except Exception as e:
            self.tg_status.config(text=f"❌ Errore: {e}", fg="red")
            
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.config_data['destination_folder'] = folder
            messagebox.showinfo("Successo", f"Cartella selezionata: {folder}")

    def finish_setup(self):
        """Salva il JSON e lancia la Dashboard"""
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config_data, f, indent=4)
        self.master.show_dashboard()

    def clear_frame(self):
        for widget in self.winfo_children():
            widget.destroy()

    def log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.update_idletasks()

class DashboardFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg="#1e1e1e")
        self.pack(fill="both", expand=True)
        
        # Carica la configurazione salvata
        try:
            with open(CONFIG_FILE, 'r') as f:
                self.config = json.load(f)
        except Exception:
            self.config = {}

        # Titolo Dashboard
        tk.Label(self, text="DASHBOARD OPERATIVA", font=("Arial", 24, "bold"), fg="white", bg="#1e1e1e").pack(pady=20)
        
        # Pannello di Stato
        status_frame = tk.Frame(self, bg="#2b2b2b", padx=20, pady=20)
        status_frame.pack(fill="x", padx=20, pady=10)

        email_text = self.config.get('imap_email', 'Non configurata')
        folder_text = self.config.get('destination_folder', 'Non selezionata')

        tk.Label(status_frame, text=f"📧 Email Monitorata: {email_text}", font=("Arial", 12), fg="#00ff00", bg="#2b2b2b").pack(anchor="w", pady=5)
        tk.Label(status_frame, text=f"📁 Cartella Destinazione: {folder_text}", font=("Arial", 12), fg="#00ff00", bg="#2b2b2b").pack(anchor="w", pady=5)
        
        # QUI C'È LA NOVITÀ: L'etichetta di stato di Ollama
        self.ollama_status_label = tk.Label(status_frame, text=" Motore AI: Controllo in corso...", font=("Arial", 12), fg="yellow", bg="#2b2b2b")
        self.ollama_status_label.pack(anchor="w", pady=5)
        
        self.ollama_ready = False # Stato iniziale

        # Area di Log in tempo reale
        self.log_area = scrolledtext.ScrolledText(self, width=80, height=15, bg="#121212", fg="#00ff00", font=("Consolas", 10))
        self.log_area.pack(pady=10, padx=20)
        self.log("[SISTEMA] Dashboard avviata. Configurazione caricata con successo.")
        self.log("[SISTEMA] In attesa di comando utente...")

        # Pulsanti di controllo
        btn_frame = tk.Frame(self, bg="#1e1e1e")
        btn_frame.pack(pady=20)

        self.btn_start = tk.Button(btn_frame, text="▶ AVVIA MONITORAGGIO", command=self.start_monitoring, bg="#4CAF50", fg="white", font=("Arial", 12, "bold"), padx=20, pady=10)
        self.btn_start.pack(side="left", padx=10)

        tk.Button(btn_frame, text="⚙ IMPOSTAZIONI", command=self.open_settings, bg="#2196F3", fg="white", font=("Arial", 12), padx=20, pady=10).pack(side="left", padx=10)
        tk.Button(btn_frame, text="↺ RESET", command=self.reset_config, bg="#f44336", fg="white", font=("Arial", 10), padx=10, pady=10).pack(side="left", padx=10)

        # IL COMANDO DI PARTENZA: Avvia il check dopo 500 millisecondi
        self.after(500, self.check_ollama_health)

    def log(self, msg):
        self.log_area.insert(tk.END, msg + "\n")
        self.log_area.see(tk.END)
        self.update_idletasks()

    def gui_log(self, msg):
        """Funzione thread-safe per scrivere nella finestra verde."""
        # FIX: Usiamo self.master invece di self.root
        self.master.after(0, self._update_log_area, msg)

    def _update_log_area(self, msg):
        self.log_area.insert(tk.END, str(msg) + "\n")
        self.log_area.see(tk.END)

    def start_monitoring(self):
        if not self.ollama_ready:
            self.gui_log("[ERRORE] Impossibile avviare: Ollama non è attivo. Avvialo e riprova.")
            return
            
        self.btn_start.config(state="disabled", text="MONITORAGGIO ATTIVO...")
        self.gui_log("[SISTEMA] Avvio loop di monitoraggio email...")
        
        import threading
        import email_monitor 
        
        thread = threading.Thread(target=email_monitor.monitor_emails, args=(self.gui_log,), daemon=True)
        thread.start()

    def open_settings(self):
        messagebox.showinfo("Impostazioni", "Funzione in sviluppo. Per ora, usa il tasto RESET per riconfigurare.")

    def reset_config(self):
        if messagebox.askyesno("Reset", "Sei sicuro? Questo cancellerà la configurazione e ti riporterà al Wizard iniziale."):
            os.remove(CONFIG_FILE)
            self.master.show_wizard()

    def gui_log(self, msg):
        """Funzione thread-safe per scrivere nella finestra verde."""
        # 'after(0, ...)' è il modo corretto per aggiornare Tkinter da un altro thread
        self.master.after(0, self._update_log_area, msg)

    def _update_log_area(self, msg):
        """Aggiorna fisicamente la casella di testo."""
        self.log_area.insert(tk.END, str(msg) + "\n")
        self.log_area.see(tk.END) # Scorri automaticamente in basso

    def finish_process(self):
        """Ripristina l'interfaccia quando il motore ha finito."""
        self.btn_start.config(state="normal", text="▶ AVVIA MONITORAGGIO")
        self.gui_log("[SISTEMA] Ciclo di monitoraggio completato. In attesa...")

    def open_settings(self):
        messagebox.showinfo("Impostazioni", "Funzione in sviluppo. Per ora, usa il tasto RESET per riconfigurare.")

    def reset_config(self):
        if messagebox.askyesno("Reset", "Sei sicuro? Questo cancellerà la configurazione e ti riporterà al Wizard iniziale."):
            os.remove(CONFIG_FILE)
            self.master.show_wizard()

    def check_ollama_health(self, retry_count=0):
        """Controlla se Ollama è attivo, forzando IPv4 e ignorando i proxy."""
        max_retries = 3
        
        # FIX 1: Usa 127.0.0.1 esplicito invece di localhost per forzare IPv4
        url = 'http://127.0.0.1:11434/api/tags'
        
        # FIX 2: Forza Python a ignorare i proxy per le connessioni locali
        import os
        os.environ['NO_PROXY'] = '127.0.0.1,localhost'

        try:
            # Timeout ridotto a 3 secondi per non bloccare la GUI
            urllib.request.urlopen(url, timeout=3)
            
            self.ollama_status_label.config(text="🤖 Motore AI: Ollama ATTIVO e Pronto", fg="#00ff00")
            self.ollama_ready = True
            self.gui_log("[SISTEMA] Ollama verificato con successo su 127.0.0.1.")
            
        except Exception as e:
            self.gui_log(f"[CHECK] Tentativo {retry_count + 1}/{max_retries} fallito: {e}")
            
            if retry_count < max_retries:
                self.after(2000, lambda: self.check_ollama_health(retry_count + 1))
            else:
                self.ollama_status_label.config(text="🤖 Motore AI: Ollama non risponde. Tentativo di avvio...", fg="orange")
                self.update_idletasks()
                
                if self.try_start_ollama():
                    self.gui_log("[SISTEMA] Ollama avviato. Attendo inizializzazione...")
                    self.after(5000, lambda: self.check_ollama_health(0))
                else:
                    self.ollama_status_label.config(text="🤖 Motore AI: OLLAMA NON DISPONIBILE", fg="red")
                    self.ollama_ready = False
                    self.btn_start.config(state="disabled", text="OLLAMA NON DISPONIBILE")
                    self.gui_log("[ERRORE] Impossibile connettersi a 127.0.0.1:11434.")

    def try_start_ollama(self):
        """Tenta di avviare Ollama in background (Windows)."""
        try:
            system = platform.system()
            if system == "Windows":
                # Percorso standard di installazione di Ollama su Windows
                ollama_path = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Ollama', 'ollama.exe')
                
                if os.path.exists(ollama_path):
                    self.gui_log(f"[SISTEMA] Trovato Ollama in: {ollama_path}")
                    # Avvia Ollama in background
                    subprocess.Popen([ollama_path], creationflags=subprocess.DETACHED_PROCESS)
                    return True
                else:
                    self.gui_log(f"[ERRORE] Ollama non trovato in: {ollama_path}")
                    # Prova anche il percorso alternativo
                    ollama_path_alt = r"C:\Program Files\Ollama\ollama.exe"
                    if os.path.exists(ollama_path_alt):
                        self.gui_log(f"[SISTEMA] Trovato Ollama in: {ollama_path_alt}")
                        subprocess.Popen([ollama_path_alt], creationflags=subprocess.DETACHED_PROCESS)
                        return True
                    else:
                        self.gui_log("[ERRORE] Ollama non installato. Scaricalo da ollama.com")
                        return False
                        
            elif system == "Linux":
                subprocess.Popen(['ollama', 'serve'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
                
        except Exception as e:
            self.gui_log(f"[ERRORE] Impossibile avviare Ollama: {e}")
        return False

    # (Puoi cancellare o ignorare il vecchio run_engine_thread e simulate_process)

    #def run_engine_thread(self):
    #   """Esegue il motore reale e cattura i log."""
    #  try:
            # Carica la configurazione per passarla al motore (se serve in futuro)
            # Per ora avviamo il main del motore passandogli la nostra funzione di log
    #        motore_automazione.main(log_callback=self.gui_log)
    #    except Exception as e:
    #        self.gui_log(f"[ERRORE CRITICO MOTORE] {e}")
    #    finally:
            # Riabilita il pulsante alla fine (usiamo after per sicurezza thread-safe)
    #        self.root.after(0, self.finish_process)

if __name__ == "__main__":
    app = App()
    app.mainloop()