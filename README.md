╔═══════════════════════════════════════════════════════════════════════════╗
║                    📖 GUIDE D'INSTALLATION & LANCEMENT                   ║
║                                                                           ║
║              Gestionnaire de Crédit Commercial v1.0                       ║
╚═══════════════════════════════════════════════════════════════════════════╝

═════════════════════════════════════════════════════════════════════════════
🔧 PRÉREQUIS
═════════════════════════════════════════════════════════════════════════════

✓ Python 3.10 ou supérieur
  Vérifier: python --version

═════════════════════════════════════════════════════════════════════════════
📦 ÉTAPE 1 : INSTALLER LES DÉPENDANCES
═════════════════════════════════════════════════════════════════════════════

Ouvrez le terminal (PowerShell, cmd, ou Terminal) dans le dossier du projet
et exécutez :

    pip install -r requirements.txt

Si cela ne fonctionne pas, installez les packages individuellement :

    pip install customtkinter==5.2.2
    pip install pillow>=10.0.0

⏳ Cela prend environ 1-2 minutes la première fois.

═════════════════════════════════════════════════════════════════════════════
🚀 ÉTAPE 2 : LANCER L'APPLICATION
═════════════════════════════════════════════════════════════════════════════

Dans le même terminal, exécutez :

    python gestionnaire_credit.py

OU (sur macOS/Linux) :

    python3 gestionnaire_credit.py

═════════════════════════════════════════════════════════════════════════════
🔐 IDENTIFIANTS DE CONNEXION
═════════════════════════════════════════════════════════════════════════════

Identifiant: Ahmed
Mot de passe: Hanout2026

(Les données sont stockées dans gestionnaire_credit.db)

═════════════════════════════════════════════════════════════════════════════
📂 STRUCTURE DU PROJET
═════════════════════════════════════════════════════════════════════════════

gestionnaire_credit/
├── gestionnaire_credit.py       ← Fichier principal (tout le code)
├── gestionnaire_credit.db       ← Base de données (créée auto)
└── requirements.txt             ← Dépendances

═════════════════════════════════════════════════════════════════════════════
✨ FONCTIONNALITÉS
═════════════════════════════════════════════════════════════════════════════

✅ Authentification sécurisée
✅ Gestion complète des clients
✅ Suivi des dettes avec plafond (2500 DH)
✅ Enregistrement des paiements
✅ Retards automatiques (30 jours)
✅ Statuts dynamiques (Actif/Avertissement/Non éligible)
✅ Dashboard avec statistiques en temps réel
✅ Tableau clients avec filtrage par statut
✅ Interface moderne avec design professionnel
✅ Base de données SQLite intégrée

═════════════════════════════════════════════════════════════════════════════
🎨 INTERFACE
═════════════════════════════════════════════════════════════════════════════

• Sidebar de navigation avec 4 modules
• 4 cartes de statistiques (Total créances, Récupéré, Actifs, Bloqués)
• Tableau dynamique des clients
• Formulaires modernes avec validation
• Code couleur intuitif (vert/orange/rouge)

═════════════════════════════════════════════════════════════════════════════
🔧 TROUBLESHOOTING
═════════════════════════════════════════════════════════════════════════════

❌ "ModuleNotFoundError: No module named 'customtkinter'"
   → pip install customtkinter==5.2.2

❌ "ModuleNotFoundError: No module named 'PIL'"
   → pip install pillow>=10.0.0

❌ L'application ne s'ouvre pas
   → Vérifiez que vous êtes dans le bon dossier
   → Essayez: python3 gestionnaire_credit.py

═════════════════════════════════════════════════════════════════════════════
📊 UTILISATION RAPIDE
═════════════════════════════════════════════════════════════════════════════

1. Connexion: Ahmed / Hanout2026

2. Module CLIENTS: Ajouter des clients avec nom + téléphone
   → Plafond crédit automatique: 2500 DH

3. Module DETTES: Sélectionner un client et ajouter une dette
   → ⚠️ Alerte si dépassement du plafond

4. Module PAIEMENTS: Enregistrer les remboursements
   → Réduit automatiquement la dette

5. DASHBOARD: Vue d'ensemble temps réel
   → Statuts mis à jour automatiquement

═════════════════════════════════════════════════════════════════════════════
💡 NOTES IMPORTANTES
═════════════════════════════════════════════════════════════════════════════

• Les retards se calculent après 30 jours sans paiement
• À partir de 3 retards, le client est "Non éligible"
• La base de données persiste les données entre les sessions
• Tous les ajouts/paiements sont horodatés automatiquement

═════════════════════════════════════════════════════════════════════════════
🎓 POUR VOTRE PROFESSEUR
═════════════════════════════════════════════════════════════════════════════

Le code est:
✓ Structuré avec des classes et des fonctions
✓ Commenté et documenté
✓ Utilise des patterns professionnels (MVC-like)
✓ Gère les erreurs et validations
✓ Utilise SQLite pour la persistance
✓ Interface moderne et responsive
✓ Prêt pour montrer en classe

═════════════════════════════════════════════════════════════════════════════

Besoin d'aide? Vérifiez que pip et Python sont installés:
    pip --version
    python --version

═════════════════════════════════════════════════════════════════════════════
