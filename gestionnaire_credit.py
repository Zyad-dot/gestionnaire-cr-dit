"""
╔═══════════════════════════════════════════════════════════════════════════╗
║                  GESTIONNAIRE DE CRÉDIT COMMERCIAL                        ║
║                    Application Desktop Python 3.10+                        ║
║                                                                           ║
║  Gestion des crédits clients pour commerce de proximité                   ║
║  Base de données SQLite intégrée • Interface CustomTkinter moderne        ║
╚═══════════════════════════════════════════════════════════════════════════╝
"""

import customtkinter as ctk
import sqlite3
from datetime import datetime, timedelta
from PIL import Image, ImageDraw
import io
import os
import re
from typing import Optional, List, Dict, Tuple

# ═════════════════════════════════════════════════════════════════════════════
# ⚙️ CONFIGURATION GLOBALE
# ═════════════════════════════════════════════════════════════════════════════

THEME_COLORS = {
    "bg_primary": "#0F172A",      # Bleu marine très foncé
    "bg_secondary": "#1E293B",    # Bleu marine clair
    "bg_tertiary": "#334155",     # Gris bleu
    "accent_blue": "#3B82F6",     # Bleu moderne
    "accent_green": "#10B981",    # Vert émeraude
    "accent_red": "#EF4444",      # Rouge alerte
    "accent_orange": "#F59E0B",   # Orange avertissement
    "text_primary": "#F8FAFC",    # Blanc cassé
    "text_secondary": "#CBD5E1",  # Gris clair
    "border": "#475569",          # Bordure subtile
}

PLAFOND_CREDIT_DEFAUT = 2500
JOURS_RETARD = 30

# ═════════════════════════════════════════════════════════════════════════════
# 🗄️ GESTION BASE DE DONNÉES
# ═════════════════════════════════════════════════════════════════════════════

class DatabaseManager:
    """Gère toutes les opérations avec SQLite"""
    
    def __init__(self, db_name: str = "gestionnaire_credit.db"):
        self.db_name = db_name
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """Retourne une connexion à la base de données"""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Crée les tables si elles n'existent pas"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Table Clients
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                telephone TEXT NOT NULL,
                date_inscription TEXT NOT NULL,
                dette_totale REAL DEFAULT 0,
                nombre_retards INTEGER DEFAULT 0,
                statut TEXT DEFAULT 'Actif',
                plafond_credit REAL DEFAULT 2500,
                date_dernier_paiement TEXT
            )
        """)
        
        # Table Dettes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dettes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                montant REAL NOT NULL,
                date TEXT NOT NULL,
                description TEXT,
                FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
            )
        """)
        
        # Table Paiements
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS paiements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                montant REAL NOT NULL,
                date TEXT NOT NULL,
                FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        conn.close()
    
    def ajouter_client(self, nom: str, telephone: str) -> Tuple[bool, str]:
        """Ajoute un nouveau client"""
        if not nom or not telephone:
            return False, "Tous les champs sont obligatoires"
        
        if not self._valider_telephone(telephone):
            return False, "Numéro de téléphone invalide (10 chiffres)"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO clients (nom, telephone, date_inscription, plafond_credit)
                VALUES (?, ?, ?, ?)
            """, (nom, telephone, datetime.now().strftime("%Y-%m-%d"), PLAFOND_CREDIT_DEFAUT))
            
            conn.commit()
            return True, "Client ajouté avec succès"
        except Exception as e:
            return False, f"Erreur: {str(e)}"
        finally:
            conn.close()
    
    def ajouter_dette(self, client_id: int, montant: float, description: str) -> Tuple[bool, str]:
        """Ajoute une dette pour un client"""
        if montant <= 0:
            return False, "Le montant doit être positif"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Vérifier le plafond
            cursor.execute("SELECT plafond_credit, dette_totale, statut FROM clients WHERE id = ?", (client_id,))
            client = cursor.fetchone()
            
            if not client:
                return False, "Client introuvable"
            
            nouvelle_dette = client['dette_totale'] + montant
            
            if nouvelle_dette > client['plafond_credit']:
                return False, f"⚠️ Plafond dépassé! Limite: {client['plafond_credit']} DH"
            
            if client['statut'] == 'Non éligible':
                return False, "❌ Ce client n'est pas éligible"
            
            # Ajouter la dette
            cursor.execute("""
                INSERT INTO dettes (client_id, montant, date, description)
                VALUES (?, ?, ?, ?)
            """, (client_id, montant, datetime.now().strftime("%Y-%m-%d"), description))
            
            # Mettre à jour la dette totale
            cursor.execute("""
                UPDATE clients SET dette_totale = ? WHERE id = ?
            """, (nouvelle_dette, client_id))
            
            conn.commit()
            return True, "Dette ajoutée avec succès"
        except Exception as e:
            return False, f"Erreur: {str(e)}"
        finally:
            conn.close()
    
    def ajouter_paiement(self, client_id: int, montant: float) -> Tuple[bool, str]:
        """Enregistre un paiement"""
        if montant <= 0:
            return False, "Le montant doit être positif"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT dette_totale FROM clients WHERE id = ?", (client_id,))
            client = cursor.fetchone()
            
            if not client:
                return False, "Client introuvable"
            
            if montant > client['dette_totale']:
                return False, f"Montant > dette ({client['dette_totale']} DH)"
            
            # Enregistrer le paiement
            cursor.execute("""
                INSERT INTO paiements (client_id, montant, date)
                VALUES (?, ?, ?)
            """, (client_id, montant, datetime.now().strftime("%Y-%m-%d")))
            
            # Mettre à jour la dette
            nouvelle_dette = client['dette_totale'] - montant
            cursor.execute("""
                UPDATE clients SET dette_totale = ?, date_dernier_paiement = ?
                WHERE id = ?
            """, (nouvelle_dette, datetime.now().strftime("%Y-%m-%d"), client_id))
            
            conn.commit()
            self.verifier_retards()
            return True, "Paiement enregistré ✓"
        except Exception as e:
            return False, f"Erreur: {str(e)}"
        finally:
            conn.close()
    
    def verifier_retards(self):
        """Vérifie et met à jour automatiquement les retards"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        today = datetime.now()
        
        cursor.execute("SELECT id, date_dernier_paiement, dette_totale FROM clients")
        clients = cursor.fetchall()
        
        for client in clients:
            if client['dette_totale'] > 0:
                if client['date_dernier_paiement']:
                    last_payment = datetime.strptime(client['date_dernier_paiement'], "%Y-%m-%d")
                    days_since = (today - last_payment).days
                    
                    if days_since >= JOURS_RETARD:
                        cursor.execute("""
                            UPDATE clients SET nombre_retards = nombre_retards + 1
                            WHERE id = ? AND ? >= ?
                        """, (client['id'], days_since, JOURS_RETARD))
        
        # Mettre à jour les statuts
        cursor.execute("""
            UPDATE clients SET statut = 'Non éligible'
            WHERE nombre_retards >= 3
        """)
        
        cursor.execute("""
            UPDATE clients SET statut = 'Avertissement'
            WHERE nombre_retards = 1 AND statut != 'Non éligible'
        """)
        
        cursor.execute("""
            UPDATE clients SET statut = 'Actif'
            WHERE nombre_retards = 0
        """)
        
        conn.commit()
        conn.close()
    
    def get_all_clients(self) -> List[Dict]:
        """Récupère tous les clients"""
        self.verifier_retards()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nom, telephone, dette_totale, nombre_retards, statut, date_dernier_paiement
            FROM clients ORDER BY nom
        """)
        clients = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return clients
    
    def get_client(self, client_id: int) -> Optional[Dict]:
        """Récupère un client spécifique"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        client = dict(cursor.fetchone()) if cursor.fetchone() else None
        conn.close()
        return client
    
    def get_statistiques(self) -> Dict:
        """Calcule les statistiques globales"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT SUM(dette_totale) as total_dettes FROM clients")
        total_dettes = cursor.fetchone()['total_dettes'] or 0
        
        cursor.execute("SELECT SUM(montant) as total_recupere FROM paiements")
        total_recupere = cursor.fetchone()['total_recupere'] or 0
        
        cursor.execute("SELECT COUNT(*) as count FROM clients WHERE statut = 'Actif'")
        clients_actifs = cursor.fetchone()['count'] or 0
        
        cursor.execute("SELECT COUNT(*) as count FROM clients WHERE statut = 'Non éligible'")
        clients_bloques = cursor.fetchone()['count'] or 0
        
        conn.close()
        
        return {
            "total_dettes": total_dettes,
            "total_recupere": total_recupere,
            "clients_actifs": clients_actifs,
            "clients_bloques": clients_bloques
        }
    
    @staticmethod
    def _valider_telephone(telephone: str) -> bool:
        """Valide un numéro de téléphone"""
        return bool(re.match(r'^\d{10}$', telephone.replace(" ", "").replace("-", "")))


# ═════════════════════════════════════════════════════════════════════════════
# 🎨 UTILITAIRES INTERFACE
# ═════════════════════════════════════════════════════════════════════════════

def create_icon(emoji: str, size: int = 24) -> ctk.CTkImage:
    """Crée une image à partir d'un emoji"""
    img = Image.new("RGBA", (size, size), color=(0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((0, -2), emoji, fill=(255, 255, 255, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))

def get_color_by_status(status: str) -> str:
    """Retourne la couleur selon le statut"""
    colors = {
        "Actif": THEME_COLORS["accent_green"],
        "Avertissement": THEME_COLORS["accent_orange"],
        "Non éligible": THEME_COLORS["accent_red"]
    }
    return colors.get(status, THEME_COLORS["text_secondary"])


# ═════════════════════════════════════════════════════════════════════════════
# 🔐 FENÊTRE LOGIN
# ═════════════════════════════════════════════════════════════════════════════

class LoginWindow(ctk.CTk):
    """Fenêtre de connexion"""
    
    def __init__(self, callback_success):
        super().__init__()
        self.callback_success = callback_success
        self.title("Gestionnaire de Crédit - Connexion")
        self.geometry("400x500")
        self.resizable(False, False)
        self.configure(fg_color=THEME_COLORS["bg_primary"])
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Configure l'interface de connexion"""
        # Header
        header = ctk.CTkFrame(self, fg_color=THEME_COLORS["bg_secondary"], corner_radius=0)
        header.pack(fill="x", pady=0)
        
        title = ctk.CTkLabel(
            header,
            text="💼 HANOUT",
            font=("Segoe UI", 28, "bold"),
            text_color=THEME_COLORS["accent_blue"]
        )
        title.pack(pady=20)
        
        subtitle = ctk.CTkLabel(
            header,
            text="Gestionnaire de Crédit Commercial",
            font=("Segoe UI", 12),
            text_color=THEME_COLORS["text_secondary"]
        )
        subtitle.pack(pady=(0, 20))
        
        # Formulaire
        form_frame = ctk.CTkFrame(self, fg_color=THEME_COLORS["bg_primary"])
        form_frame.pack(fill="both", expand=True, padx=30, pady=40)
        
        # Username
        ctk.CTkLabel(
            form_frame,
            text="👤 Identifiant",
            font=("Segoe UI", 11, "bold"),
            text_color=THEME_COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, 8))
        
        self.username_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="Ahmed",
            fg_color=THEME_COLORS["bg_secondary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11),
            height=45
        )
        self.username_entry.pack(fill="x", pady=(0, 20))
        
        # Password
        ctk.CTkLabel(
            form_frame,
            text="🔐 Mot de passe",
            font=("Segoe UI", 11, "bold"),
            text_color=THEME_COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, 8))
        
        self.password_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="••••••••",
            show="•",
            fg_color=THEME_COLORS["bg_secondary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11),
            height=45
        )
        self.password_entry.pack(fill="x", pady=(0, 25))
        self.password_entry.bind("<Return>", lambda e: self._login())
        
        # Message erreur
        self.error_label = ctk.CTkLabel(
            form_frame,
            text="",
            text_color=THEME_COLORS["accent_red"],
            font=("Segoe UI", 10)
        )
        self.error_label.pack(pady=(0, 15))
        
        # Bouton connexion
        login_btn = ctk.CTkButton(
            form_frame,
            text="🚀 CONNEXION",
            command=self._login,
            fg_color=THEME_COLORS["accent_blue"],
            hover_color=THEME_COLORS["accent_green"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 12, "bold"),
            height=45,
            corner_radius=8
        )
        login_btn.pack(fill="x", pady=(10, 0))
    
    def _login(self):
        """Vérifie les identifiants"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if username == "Ahmed" and password == "Hanout2026":
            self.destroy()
            self.callback_success()
        else:
            self.error_label.configure(text="❌ Identifiant ou mot de passe incorrect")
            self.password_entry.delete(0, "end")


# ═════════════════════════════════════════════════════════════════════════════
# 📊 FENÊTRE DASHBOARD PRINCIPALE
# ═════════════════════════════════════════════════════════════════════════════

class DashboardWindow(ctk.CTk):
    """Fenêtre principale du dashboard"""
    
    def __init__(self):
        super().__init__()
        self.title("Gestionnaire de Crédit Commercial")
        self.geometry("1200x700")
        self.configure(fg_color=THEME_COLORS["bg_primary"])
        
        self.db = DatabaseManager()
        self.current_page = "dashboard"
        
        self._setup_ui()
        self._refresh_all()
    
    def _setup_ui(self):
        """Configure l'interface principale"""
        # Main container
        main_container = ctk.CTkFrame(self, fg_color=THEME_COLORS["bg_primary"])
        main_container.pack(fill="both", expand=True)
        
        # ═══════════════════════════════════════════════════════════════════════
        # SIDEBAR
        # ═══════════════════════════════════════════════════════════════════════
        self.sidebar = ctk.CTkFrame(main_container, fg_color=THEME_COLORS["bg_secondary"], width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        # Logo sidebar
        logo = ctk.CTkLabel(
            self.sidebar,
            text="💼\nHANOUT",
            font=("Segoe UI", 16, "bold"),
            text_color=THEME_COLORS["accent_blue"],
            justify="center"
        )
        logo.pack(pady=20)
        
        ctk.CTkLabel(
            self.sidebar,
            text="────────────",
            text_color=THEME_COLORS["border"]
        ).pack()
        
        # Boutons navigation
        self.btn_dashboard = ctk.CTkButton(
            self.sidebar,
            text="📊 Dashboard",
            command=lambda: self._switch_page("dashboard"),
            fg_color=THEME_COLORS["bg_tertiary"],
            hover_color=THEME_COLORS["accent_blue"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=45,
            corner_radius=8
        )
        self.btn_dashboard.pack(fill="x", padx=10, pady=(10, 5))
        
        self.btn_clients = ctk.CTkButton(
            self.sidebar,
            text="👥 Clients",
            command=lambda: self._switch_page("clients"),
            fg_color=THEME_COLORS["bg_tertiary"],
            hover_color=THEME_COLORS["accent_blue"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=45,
            corner_radius=8
        )
        self.btn_clients.pack(fill="x", padx=10, pady=5)
        
        self.btn_dettes = ctk.CTkButton(
            self.sidebar,
            text="📝 Dettes",
            command=lambda: self._switch_page("dettes"),
            fg_color=THEME_COLORS["bg_tertiary"],
            hover_color=THEME_COLORS["accent_blue"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=45,
            corner_radius=8
        )
        self.btn_dettes.pack(fill="x", padx=10, pady=5)
        
        self.btn_paiements = ctk.CTkButton(
            self.sidebar,
            text="💵 Paiements",
            command=lambda: self._switch_page("paiements"),
            fg_color=THEME_COLORS["bg_tertiary"],
            hover_color=THEME_COLORS["accent_blue"],
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=45,
            corner_radius=8
        )
        self.btn_paiements.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            self.sidebar,
            text="────────────",
            text_color=THEME_COLORS["border"]
        ).pack(pady=(20, 10))
        
        # Bouton quitter
        btn_quit = ctk.CTkButton(
            self.sidebar,
            text="🚪 Quitter",
            command=self.quit,
            fg_color=THEME_COLORS["accent_red"],
            hover_color="#B91C1C",
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=8
        )
        btn_quit.pack(fill="x", padx=10, pady=(0, 10))
        
        # ═══════════════════════════════════════════════════════════════════════
        # CONTENT AREA
        # ═══════════════════════════════════════════════════════════════════════
        self.content_frame = ctk.CTkFrame(main_container, fg_color=THEME_COLORS["bg_primary"])
        self.content_frame.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        
        # Page Dashboard
        self.dashboard_frame = ctk.CTkFrame(self.content_frame, fg_color=THEME_COLORS["bg_primary"])
        self.dashboard_frame.pack(fill="both", expand=True)
        
        # Statistiques
        stats_frame = ctk.CTkFrame(self.dashboard_frame, fg_color=THEME_COLORS["bg_primary"])
        stats_frame.pack(fill="x", pady=(0, 20))
        
        self._create_stat_card(stats_frame, "📊 Total Créances", "total_dettes", 0)
        self._create_stat_card(stats_frame, "✅ Total Récupéré", "total_recupere", 1)
        self._create_stat_card(stats_frame, "👥 Clients Actifs", "clients_actifs", 2)
        self._create_stat_card(stats_frame, "❌ Clients Bloqués", "clients_bloques", 3)
        
        # Tableau clients
        table_label = ctk.CTkLabel(
            self.dashboard_frame,
            text="📋 Tableau des Clients",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_COLORS["text_primary"]
        )
        table_label.pack(anchor="w", pady=(20, 10))
        
        # Frame tableau avec scrollbar
        table_frame = ctk.CTkFrame(self.dashboard_frame, fg_color=THEME_COLORS["bg_secondary"], corner_radius=8)
        table_frame.pack(fill="both", expand=True)
        
        # Canvas + Scrollbar
        self.canvas = ctk.CTkCanvas(
            table_frame,
            bg=THEME_COLORS["bg_secondary"],
            highlightthickness=0,
            height=250
        )
        scrollbar = ctk.CTkScrollbar(table_frame, command=self.canvas.yview)
        self.scrollable_frame = ctk.CTkFrame(self.canvas, fg_color=THEME_COLORS["bg_secondary"])
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Page Clients
        self.clients_frame = ctk.CTkFrame(self.content_frame, fg_color=THEME_COLORS["bg_primary"])
        
        ctk.CTkLabel(
            self.clients_frame,
            text="➕ Ajouter un Client",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, 15))
        
        form_clients = ctk.CTkFrame(self.clients_frame, fg_color=THEME_COLORS["bg_secondary"], corner_radius=8)
        form_clients.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(form_clients, text="Nom", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(15, 5))
        self.entry_client_nom = ctk.CTkEntry(
            form_clients,
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40
        )
        self.entry_client_nom.pack(fill="x", padx=15, pady=(0, 10))
        
        ctk.CTkLabel(form_clients, text="Téléphone", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(10, 5))
        self.entry_client_tel = ctk.CTkEntry(
            form_clients,
            placeholder_text="0123456789",
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40
        )
        self.entry_client_tel.pack(fill="x", padx=15, pady=(0, 15))
        
        btn_add_client = ctk.CTkButton(
            form_clients,
            text="✅ Ajouter Client",
            command=self._ajouter_client,
            fg_color=THEME_COLORS["accent_green"],
            hover_color="#059669",
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=40
        )
        btn_add_client.pack(fill="x", padx=15, pady=15)
        
        self.status_clients = ctk.CTkLabel(
            self.clients_frame,
            text="",
            text_color=THEME_COLORS["accent_green"]
        )
        self.status_clients.pack(pady=(10, 0))
        
        # Page Dettes
        self.dettes_frame = ctk.CTkFrame(self.content_frame, fg_color=THEME_COLORS["bg_primary"])
        
        ctk.CTkLabel(
            self.dettes_frame,
            text="➕ Ajouter une Dette",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, 15))
        
        form_dettes = ctk.CTkFrame(self.dettes_frame, fg_color=THEME_COLORS["bg_secondary"], corner_radius=8)
        form_dettes.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(form_dettes, text="Client", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(15, 5))
        self.combo_client_dette = ctk.CTkComboBox(
            form_dettes,
            values=["Sélectionner un client..."],
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40,
            state="readonly"
        )
        self.combo_client_dette.pack(fill="x", padx=15, pady=(0, 10))
        self.combo_client_dette.set("Sélectionner un client...")
        
        ctk.CTkLabel(form_dettes, text="Montant (DH)", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(10, 5))
        self.entry_montant_dette = ctk.CTkEntry(
            form_dettes,
            placeholder_text="500",
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40
        )
        self.entry_montant_dette.pack(fill="x", padx=15, pady=(0, 10))
        
        ctk.CTkLabel(form_dettes, text="Description", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(10, 5))
        self.entry_desc_dette = ctk.CTkEntry(
            form_dettes,
            placeholder_text="Achat marchandises",
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40
        )
        self.entry_desc_dette.pack(fill="x", padx=15, pady=(0, 15))
        
        btn_add_dette = ctk.CTkButton(
            form_dettes,
            text="✅ Ajouter Dette",
            command=self._ajouter_dette,
            fg_color=THEME_COLORS["accent_blue"],
            hover_color="#1D4ED8",
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=40
        )
        btn_add_dette.pack(fill="x", padx=15, pady=15)
        
        self.status_dettes = ctk.CTkLabel(
            self.dettes_frame,
            text="",
            text_color=THEME_COLORS["accent_green"]
        )
        self.status_dettes.pack(pady=(10, 0))
        
        # Page Paiements
        self.paiements_frame = ctk.CTkFrame(self.content_frame, fg_color=THEME_COLORS["bg_primary"])
        
        ctk.CTkLabel(
            self.paiements_frame,
            text="💵 Enregistrer un Paiement",
            font=("Segoe UI", 13, "bold"),
            text_color=THEME_COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, 15))
        
        form_paiements = ctk.CTkFrame(self.paiements_frame, fg_color=THEME_COLORS["bg_secondary"], corner_radius=8)
        form_paiements.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(form_paiements, text="Client", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(15, 5))
        self.combo_client_paiement = ctk.CTkComboBox(
            form_paiements,
            values=["Sélectionner un client..."],
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40,
            state="readonly"
        )
        self.combo_client_paiement.pack(fill="x", padx=15, pady=(0, 10))
        self.combo_client_paiement.set("Sélectionner un client...")
        
        ctk.CTkLabel(form_paiements, text="Montant (DH)", text_color=THEME_COLORS["text_primary"]).pack(anchor="w", padx=15, pady=(10, 5))
        self.entry_montant_paiement = ctk.CTkEntry(
            form_paiements,
            placeholder_text="500",
            fg_color=THEME_COLORS["bg_tertiary"],
            border_color=THEME_COLORS["border"],
            text_color=THEME_COLORS["text_primary"],
            height=40
        )
        self.entry_montant_paiement.pack(fill="x", padx=15, pady=(0, 15))
        
        btn_add_paiement = ctk.CTkButton(
            form_paiements,
            text="✅ Enregistrer Paiement",
            command=self._ajouter_paiement,
            fg_color=THEME_COLORS["accent_green"],
            hover_color="#059669",
            text_color=THEME_COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
            height=40
        )
        btn_add_paiement.pack(fill="x", padx=15, pady=15)
        
        self.status_paiements = ctk.CTkLabel(
            self.paiements_frame,
            text="",
            text_color=THEME_COLORS["accent_green"]
        )
        self.status_paiements.pack(pady=(10, 0))
    
    def _create_stat_card(self, parent, title: str, key: str, column: int):
        """Crée une carte de statistique"""
        card = ctk.CTkFrame(parent, fg_color=THEME_COLORS["bg_secondary"], corner_radius=8)
        card.grid(row=0, column=column, padx=5, pady=5, sticky="nsew")
        parent.grid_columnconfigure(column, weight=1)
        
        label_title = ctk.CTkLabel(
            card,
            text=title,
            font=("Segoe UI", 10),
            text_color=THEME_COLORS["text_secondary"]
        )
        label_title.pack(anchor="w", padx=15, pady=(15, 5))
        
        label_value = ctk.CTkLabel(
            card,
            text="0",
            font=("Segoe UI", 20, "bold"),
            text_color=THEME_COLORS["accent_blue"]
        )
        label_value.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Stocker pour mise à jour
        if not hasattr(self, 'stat_labels'):
            self.stat_labels = {}
        self.stat_labels[key] = label_value
    
    def _switch_page(self, page_name: str):
        """Change de page"""
        self.current_page = page_name
        
        # Masquer tous les frames
        self.dashboard_frame.pack_forget()
        self.clients_frame.pack_forget()
        self.dettes_frame.pack_forget()
        self.paiements_frame.pack_forget()
        
        # Afficher la bonne page
        if page_name == "dashboard":
            self.dashboard_frame.pack(fill="both", expand=True)
        elif page_name == "clients":
            self.clients_frame.pack(fill="both", expand=True)
        elif page_name == "dettes":
            self.dettes_frame.pack(fill="both", expand=True)
        elif page_name == "paiements":
            self.paiements_frame.pack(fill="both", expand=True)
        
        self._refresh_all()
    
    def _refresh_all(self):
        """Rafraîchit tous les éléments"""
        clients = self.db.get_all_clients()
        
        # Mettre à jour combobox
        client_names = [f"{c['nom']} ({c['id']})" for c in clients]
        
        if self.combo_client_dette.cget("values") != client_names:
            self.combo_client_dette.configure(values=client_names)
            self.combo_client_paiement.configure(values=client_names)
        
        # Mettre à jour stats
        stats = self.db.get_statistiques()
        if hasattr(self, 'stat_labels'):
            self.stat_labels["total_dettes"].configure(text=f"{stats['total_dettes']:.0f} DH")
            self.stat_labels["total_recupere"].configure(text=f"{stats['total_recupere']:.0f} DH")
            self.stat_labels["clients_actifs"].configure(text=str(stats['clients_actifs']))
            self.stat_labels["clients_bloques"].configure(text=str(stats['clients_bloques']))
        
        # Mettre à jour tableau
        self._update_table(clients)
    
    def _update_table(self, clients: List[Dict]):
        """Met à jour le tableau des clients"""
        # Effacer les anciennes lignes
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        # Header
        header_frame = ctk.CTkFrame(self.scrollable_frame, fg_color=THEME_COLORS["bg_tertiary"], corner_radius=4)
        header_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        headers = ["Nom", "Téléphone", "Dette", "Retards", "Dernier Paiement", "Statut"]
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                header_frame,
                text=header,
                font=("Segoe UI", 10, "bold"),
                text_color=THEME_COLORS["text_primary"]
            ).pack(side="left", fill="both", expand=True, padx=10, pady=12)
        
        # Lignes clients
        for client in clients:
            row_frame = ctk.CTkFrame(self.scrollable_frame, fg_color=THEME_COLORS["bg_secondary"], corner_radius=4)
            row_frame.pack(fill="x", padx=10, pady=3)
            
            status_color = get_color_by_status(client['statut'])
            
            # Cells
            cells = [
                client['nom'],
                client['telephone'],
                f"{client['dette_totale']:.0f} DH",
                str(client['nombre_retards']),
                client['date_dernier_paiement'] or "Jamais",
                f"● {client['statut']}"
            ]
            
            for i, cell in enumerate(cells):
                if i == len(cells) - 1:
                    text_color = status_color
                else:
                    text_color = THEME_COLORS["text_primary"]
                
                ctk.CTkLabel(
                    row_frame,
                    text=cell,
                    font=("Segoe UI", 10),
                    text_color=text_color
                ).pack(side="left", fill="both", expand=True, padx=10, pady=12)
    
    def _ajouter_client(self):
        """Ajoute un client"""
        nom = self.entry_client_nom.get().strip()
        telephone = self.entry_client_tel.get().strip()
        
        success, message = self.db.ajouter_client(nom, telephone)
        
        self.status_clients.configure(
            text=message,
            text_color=THEME_COLORS["accent_green"] if success else THEME_COLORS["accent_red"]
        )
        
        if success:
            self.entry_client_nom.delete(0, "end")
            self.entry_client_tel.delete(0, "end")
            self._refresh_all()
    
    def _ajouter_dette(self):
        """Ajoute une dette"""
        combo_value = self.combo_client_dette.get()
        
        if combo_value == "Sélectionner un client..." or not combo_value:
            self.status_dettes.configure(
                text="❌ Sélectionnez un client",
                text_color=THEME_COLORS["accent_red"]
            )
            return
        
        try:
            client_id = int(combo_value.split("(")[-1].rstrip(")"))
            montant = float(self.entry_montant_dette.get())
            description = self.entry_desc_dette.get().strip()
            
            success, message = self.db.ajouter_dette(client_id, montant, description)
            
            self.status_dettes.configure(
                text=message,
                text_color=THEME_COLORS["accent_green"] if success else THEME_COLORS["accent_red"]
            )
            
            if success:
                self.entry_montant_dette.delete(0, "end")
                self.entry_desc_dette.delete(0, "end")
                self._refresh_all()
        except ValueError:
            self.status_dettes.configure(
                text="❌ Montant invalide",
                text_color=THEME_COLORS["accent_red"]
            )
    
    def _ajouter_paiement(self):
        """Enregistre un paiement"""
        combo_value = self.combo_client_paiement.get()
        
        if combo_value == "Sélectionner un client..." or not combo_value:
            self.status_paiements.configure(
                text="❌ Sélectionnez un client",
                text_color=THEME_COLORS["accent_red"]
            )
            return
        
        try:
            client_id = int(combo_value.split("(")[-1].rstrip(")"))
            montant = float(self.entry_montant_paiement.get())
            
            success, message = self.db.ajouter_paiement(client_id, montant)
            
            self.status_paiements.configure(
                text=message,
                text_color=THEME_COLORS["accent_green"] if success else THEME_COLORS["accent_red"]
            )
            
            if success:
                self.entry_montant_paiement.delete(0, "end")
                self._refresh_all()
        except ValueError:
            self.status_paiements.configure(
                text="❌ Montant invalide",
                text_color=THEME_COLORS["accent_red"]
            )


# ═════════════════════════════════════════════════════════════════════════════
# 🚀 MAIN - POINT D'ENTRÉE
# ═════════════════════════════════════════════════════════════════════════════

def main():
    """Lance l'application"""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # Fenêtre login
    def open_dashboard():
        dashboard = DashboardWindow()
        dashboard.mainloop()
    
    login = LoginWindow(callback_success=open_dashboard)
    login.mainloop()


if __name__ == "__main__":
    main()
