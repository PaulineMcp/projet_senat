""" Page de la liste des discussions """
# Import des librairies
import streamlit as st 
import pandas as pd
from pathlib import Path
import sys
from fonctions.fonctions_archivage import change_active_disc

# Constantes
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils import *

############### RECUPERATION DES DONNEES #############

###############     PAGE        ###############
with st.container(horizontal_alignment="center") :
# Bouton de retour recherche
    with st.container(width="content"):
        with st.container(horizontal= "True", horizontal_alignment="right"):
            if st.button("Retourner à la recherche"):
                st.switch_page("pages/recherche.py")
        st.space("medium")
        with st.container():
            # Liste des tableaux
            st.write("Liste de tous les tableaux déjà créés")
                    
            with get_db() as conn:
                df = pd.read_sql("SELECT * FROM discussion", conn)
                #dict_disc = dict(zip(df["id_disc"].astype(str),df["is_active"]))

            for _, ligne in df.iterrows():

                with st.container(horizontal= True, vertical_alignment = "center"): 
                    if st.button(ligne["titre_disc_long"], key=f"{ligne["id_disc"]}"):
                        st.query_params["discussion_choisie"] = ligne["id_disc"]
                        st.switch_page("pages/afficher_tab.py",
                                    query_params={"discussion_choisie": str(ligne["id_disc"]), "page_choisie": 1}),
                    with st.container(horizontal=True, gap = None, width="content"): 
                        if st.toggle("archivage", key=f"toggle-{ligne["id_disc"]}", label_visibility = "hidden", value = ligne["is_active"],width=40) :
                            change_active_disc(ligne["id_disc"], 1)
                            st.write("Discussion active")
                        else :
                            change_active_disc(ligne["id_disc"], 0)
                            st.write("Discussion archivée",)
        st.space("large")
        with st.container(border = True, width=800):
            st.markdown("<h4>Tableau archivé ou actif ?</h4>", unsafe_allow_html=True)
            st.space("xsmall")
            st.markdown(
                """
                <div style ='text-justify: auto;'>
                    Lorsqu'un tableau est 
                    <span style=' background-color :#919191 ; padding:0.1rem 0.3rem; border-radius:999px; font-size: 16px;'>archivé</span>,
                    cela signifie qu'il n'est plus mis à jour automatiquement. \
                    C'est particulièrement pertinent pour les textes qui ne sont plus en cours d'examen.
                    Un tableau
                    <span style=' background-color :#919191; padding:0.1rem 0.3rem; border-radius:999px; font-size: 16px;'>archivé</span>
                    peut-être passé en
                    <span style='background-color :#347F76; padding:0.1rem 0.3rem; border-radius:999px; font-size: 16px;'>actif</span>
                    à tout moment.
                    Dès lors, les données seront mises à jour dans les minutes qui suivent, à la prochaine actualisation.
                </div>""",
                unsafe_allow_html=True)
            st.space("small")
            st.markdown(
                """
                <div>Il est recommandé de régulièrement passer en
                <span style=' background-color :#919191 ; padding:0.1rem 0.3rem; border-radius:999px; font-size: 16px;'>archivé</span>
                les discussions que vous n'utilisez plus (pour faciliter le travail du serveur web).
                </div>
                """,
                unsafe_allow_html=True)
            
            st.markdown("💻 vous dit 🙏🏻")