""" Page d'accueil """

###############     IMPORTS     ###############

# Import des librairies
import streamlit as st 
import pandas as pd
import requests
from bs4 import BeautifulSoup
import sqlite3
from pathlib import Path
from PIL import Image

import streamlit as st
from pathlib import Path



###############     PAGE     ###############
icone = Image.open("images/almond.png")

#icone = Image.open(Path(__file__).resolve().parent / "almond.png")
st.set_page_config(page_title = "Accueil", page_icon = icone, layout = "wide")

col_gauche, col_centre, col_droite = st.columns([1,3,1])
with col_centre :
    with st.container(width=800):
        st.space("xxlarge")

        st.title("Bienvenue sur le site de suivi des amendements GEST*")
        st.write("Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occ")

        st.space("large")

        with st.container(key="boutons_navigation"):
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("Rechercher un tableau", width="stretch"):
                    st.switch_page("pages/recherche.py")

            with col2:   
                if st.button("Créer un tableau", width="stretch"):
                    st.switch_page("pages/formulaire_creation.py")

            with col3:
                if st.button("Voir la liste complète des tableaux déjà créés",wrap = True):
                    st.switch_page("pages/liste_discussions.py")

    st.space("large")
    with st.container(horizontal=True, width=800, horizontal_alignment="center", vertical_alignment="center"):
            st.write("Besoin d'aide ?")
            if st.button("Voir le tutoriel") :
                            st.switch_page("pages/tutoriel.py")
            