# Gestion de la navigation
from utils import *

# Configuration de la page : en premier
# Paramétrage des paramètres persistants des connexions
def initialiser_db():
    with sqlite3.connect(DB_PATH, timeout=30) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys = ON")
st.set_page_config(layout="wide")

import streamlit as st
import streamlit.components.v1 as components



def scroll_to_anchor():
    st.iframe(
        """
        <script>
        const parentWindow = window.parent;
        const parentDocument = parentWindow.document;

        let lastHash = "";

        function scrollToAnchor() {
            const hash = parentWindow.location.hash;

            if (!hash) return;

            const id = decodeURIComponent(hash.substring(1));
            const element = parentDocument.getElementById(id);

            if (element) {
                element.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        }

        // Détecter les changements d'URL
        parentWindow.addEventListener("hashchange", () => {
            lastHash = parentWindow.location.hash;
            setTimeout(scrollToAnchor, 100);
        });

        // Surveiller les modifications du DOM de Streamlit
        const observer = new MutationObserver(() => {
            const hash = parentWindow.location.hash;

            if (hash && hash !== lastHash) {
                lastHash = hash;
                scrollToAnchor();
            } else if (hash) {
                scrollToAnchor();
            }
        });

        observer.observe(parentDocument.body, {
            childList: true,
            subtree: true
        });

        // Premier chargement
        lastHash = parentWindow.location.hash;

        let attempts = 0;

        const interval = setInterval(() => {
            scrollToAnchor();
            attempts++;

            if (attempts >= 40) {
                clearInterval(interval);
            }
        }, 250);

        </script>
        """,
        height=1
    )

scroll_to_anchor()
# Initialisation de la base de données
initialiser_db()

accueil = st.Page("pages/accueil.py", title="Accueil", default=True)
creer_discussion = st.Page("pages/creer_discussion.py", title = "Créer une discussion")
recherche = st.Page("pages/recherche.py", title="Recherche")
discussions = st.Page("pages/liste_discussions.py", title="Discussions")
afficher_tab_amdts = st.Page("pages/afficher_tab_amdts.py", title="Afficher tab amdts")
vue_seule_tab_amdts = st.Page("pages/vue_seule_tab_amdts.py", title="Afficher tab amdts vue seule")
tutoriel = st.Page("pages/tutoriel.py", title="Tutoriel")

pg = st.navigation([accueil, creer_discussion, recherche, discussions, afficher_tab_amdts, vue_seule_tab_amdts, tutoriel
                    ])

def load_css(file_name):
    with open(file_name, encoding="utf-8") as f:
        css = f.read()
    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )

# Charger le CSS
load_css("style.css")



st.markdown(
    """
    <style>
        /* Le conteneur entier (titre + bouton) est collé en haut */
        .st-key-header_site {
            position: fixed;
            padding : 5px;
            top: 0.4rem;
            left: 0.75rem;
            z-index: 999991;
            width: 100%;
            align-items: center;      /* alignement vertical titre / bouton */
        }
        .st-key-header_site p { margin: 0; }   /* retire la marge du texte */

        /* Le contenu des pages commence sous le header */
        .block-container { padding-top: 4rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="header_site", horizontal=True, vertical_alignment="center"):
    col_button, col_titre = st.columns([1,2])
    with col_button :
        if st.button("🏠 Accueil", key="btn_accueil"):
            st.switch_page("pages/accueil.py")
    with col_titre : 
        st.markdown('<p style="font-size:30px;">Suivi des amendements du Sénat</p>', unsafe_allow_html=True)
        
pg.run()