""" Affichage des résultats de la recherche """
###############     IMPORTS        ###############
# Import des librairies
import streamlit as st
from pathlib import Path
import pandas as pd
import sys

# Constantes
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils import *

###############     PAGE        ###############
        
col_gauche, col_centre, col_droite = st.columns([1,3,1])
with col_centre :
    with st.container(vertical_alignment = "center", border = True):

        st.markdown("<h1 style='text-align: center;'>Rechercher une discussion</h1>", unsafe_allow_html=True)

        with st.container(horizontal=True, vertical_alignment="bottom") : 
            recherche = st.text_input("Recherche un PJL mot clé", placeholder="Mot-clé : agriculture, finance, écologie...", label_visibility = "hidden")
            if st.button("Rechercher", shortcut = "Enter"):
                st.session_state["recherche_active"] = True
        
        if st.session_state.get("recherche_active") and recherche:
            with get_db() as conn :
                result_recherche = pd.read_sql(
                    """
                    SELECT *
                    FROM discussion
                    WHERE titre_disc_long LIKE ?
                    """,
                    conn,
                    params=(f"%{recherche}%",),
                )

                if result_recherche.empty:
                    st.info("Aucun résultat")

                for _, ligne in result_recherche.iterrows():
                    if st.button(ligne["titre_disc_long"], key=f"{ligne["id_disc"]}"):
                        st.query_params["discussion_choisie"] = ligne["id_disc"]
                        st.switch_page("pages/afficher_tab_amdts.py",
                            query_params={"discussion_choisie": str(ligne["id_disc"])})  

    # Suite aux résultats de la recherche
    st.space("large")
    with st.container() :
        st.markdown("<p style='text-align: center;'>Vous n'avez pas trouvé le tableau que vous cherchez ?</p>",unsafe_allow_html=True,)
        col1, col2, col3 = st.columns([2, 1, 5], gap="small")
        with st.container(horizontal=True, vertical_alignment="center",horizontal_alignment="center"):
            if st.button("Créer le tableau"):
                st.switch_page("pages/creer_discussion.py")
            st.write("ou")
            if st.button("Voir tous les tableaux déjà ajoutés"):
                st.switch_page("pages/liste_discussions.py")