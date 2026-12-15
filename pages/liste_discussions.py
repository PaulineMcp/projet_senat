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
                        st.switch_page("pages/afficher_tab_amdts.py",
                                    query_params={"discussion_choisie": str(ligne["id_disc"]), "page_choisie": 1}),
                    with st.container(horizontal=True, gap = None, width="content"): 
                        if st.toggle("archivage", key=f"toggle-{ligne["id_disc"]}", label_visibility = "hidden", value = ligne["is_active"],width=40) :
                            change_active_disc(ligne["id_disc"], 1)
                            st.write("Discussion active")
                        else :
                            change_active_disc(ligne["id_disc"], 0)
                            st.write("Discussion archivée",)