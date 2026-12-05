############### IMPORTS ###############
import streamlit as st
import sys
import sqlite3
import tempfile
import os
import math
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import Paragraph
from fonctions.exports import exporter_bdd
import re

from pathlib import Path
import pandas as pd
from fonctions.exports import exporter_csv
from pages.pdf_generation import df2table, generer_pdf, encadrer_vote, style_article, style_partie, style_vote, style_titre, generer_content

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_infos_disc,retrieve_info_articles, retrieve_1_partie, retrieve_tab_autres_parties, retrieve_tab, retrieve_tab_to_aff

from fonctions.fonctions_tableau.display_tab import display_titre_resume_article, display_vote, display_tab
from fonctions.fonctions_scrapping_cleaning.fonctions_cleaning import abrev_article, ffill_df
from pages.fonctions_pages import get_nb_pages, get_borne_min, get_borne_max, afficher_pagination
from utils import *

#@st.fragment(run_every="1800s")
def afficher_page(search):

    # Récupérer les données
    df = retrieve_tab_to_aff(search)
    df = df.sort_values(["rank_bloc", "ordre_examen"])

    if df.empty:
        st.warning("Aucune donnée disponible pour cette discussion.")
        return

    # Récupérer les infos du tableau
    df_infos_disc = retrieve_infos_disc(search)
    if df_infos_disc.empty:
        st.error("Impossible de récupérer les informations de la discussion.")
        return

    titre_discussion = (df_infos_disc["titre_disc_long"].iloc[0])
    lien_dossier_discussion = (df_infos_disc["lien_dossier"].iloc[0])
    lien_note_discussion = (df_infos_disc["lien_note"].iloc[0])
    titre_partie = ""
    ####id_partie = (df_infos_disc["id_partie"].iloc[0]) à corriger

    # Récupérer les infos sur les articles (vote, résumés)
    df_votes_articles = retrieve_info_articles(search)
    if df_votes_articles.empty:
        dict_votes_articles = {}
        dict_resumes = {}
    else:
        dict_votes_articles = dict(
            zip(df_votes_articles["id_article"].astype(str),
                df_votes_articles["proposition_vote_article"]))

        dict_resumes = dict(zip(df_votes_articles["id_article"].astype(str),
                                df_votes_articles["resume_article"]))

    # Dictionnaires de modifications en attente
    st.session_state.setdefault("pending_resumes",{})
    st.session_state.setdefault("pending_votes",{})
    st.session_state.setdefault("pending_amdt",{})
    resumes = st.session_state["pending_resumes"]
    votes = st.session_state["pending_votes"]

    # Titre
    with st.container():
        st.markdown(f"""<h1 style='text-align:center;'>Amendements liés au {titre_discussion}</h1>""",unsafe_allow_html=True)

    # Boutons
    col_vide, col_buttons = st.columns([4, 1])

    with col_buttons:

        if lien_note_discussion:
            st.link_button("Lien vers la note du groupe",lien_note_discussion)
        if lien_dossier_discussion:
            st.link_button("Lien vers le dossier législatif",lien_dossier_discussion)
        if st.button("Lien vers la version «sans édition possible»",width="stretch"):
            st.query_params["discussion_choisie"] = search
            st.switch_page("pages/vue_seule_tab_amdts.py")

    st.space("medium")

    # Pagination
    max_bloc = df["rank_bloc"].max()

    nb_pages = get_nb_pages(int(max_bloc))
    page_key = f"page_actuelle_{search}"

    if page_key not in st.session_state:
        st.session_state[page_key] = 1
    st.session_state[page_key] = min(max(1, st.session_state[page_key]),nb_pages)

    page_actuelle = st.session_state[page_key]

    borne_min = get_borne_min(page_actuelle)
    borne_max = get_borne_max(borne_min)

    # Boutons de pagination.
    with st.container(horizontal=True,horizontal_alignment="center",vertical_alignment="center"):
        afficher_pagination(page_actuelle, nb_pages, page_key, search, "haut")

    # --------------------------------------------------
    # 7. AFFICHAGE DES PARTIES ET DES ARTICLES
    # --------------------------------------------------
    st.write(borne_min)
    st.write(borne_max)
        
    df_page = df[df["rank_bloc"].between(borne_min, borne_max)]
    st.header(titre_partie)

    blocs = df_page["id_bloc"].unique()

    for id_bloc in blocs:

        df_by_bloc = df_page[(df_page["id_bloc"] == id_bloc)]
        #df_bloc_amdt_actifs = df_by_bloc[df_by_bloc["amdt"].notna()& (pd.to_numeric(df_by_bloc["is_active"], errors="coerce") == 1)]

        if df_by_bloc.empty :
            print("Pas d'amdt")
        else : 
            # Afficher le titre de la partie si c'est une nouvelle partie
            new_titre_partie = df_by_bloc["titre_partie"].iloc[0]
            id_partie = df_by_bloc["id_partie"].unique()[0]
            if new_titre_partie != titre_partie : 
                titre_partie = new_titre_partie
                st.header(titre_partie)


        id_article = df_by_bloc["id_article"].unique()
        article = df_by_bloc["article"].unique()

        # Afficher titre de l'article et son résumé (et si besoin le vote)
        display_titre_resume_article(id_article, article, id_partie, dict_resumes, resumes)

        

        est_article_add = "add" in str(article).lower()

        if df_by_bloc.empty: # si aucun amendements actifs
            st.write("Pas d'amendement")
            
            if not est_article_add and df_by_bloc["is_last"].unique() == 1 :
                display_vote(False, dict_votes_articles, id_article, article, votes, id_partie)

        else:

            #display_tab(df_by_bloc, article, id_partie)
            st.dataframe(df_by_bloc)

            if not est_article_add and df_by_bloc["is_last"].unique() == 1 :
                display_vote(False, dict_votes_articles, id_article, article, votes, id_partie)

        st.space("xlarge")

    afficher_pagination(page_actuelle, nb_pages, page_key, search, "bas")        

        ##
    ### Bouton de sauvegarde ###

#    if st.button("Sauvegarder les modifications",type="primary"):
#        succes = sauvegarder_modifications()
#        if succes:
#            st.success("Modifications enregistrées avec succès !")


 

############### LANCEMENT DE LA PAGE ###############

search = st.query_params.get("discussion_choisie")
if search:
    afficher_page(search)
#    afficher_boutons_download(search)


else:
    st.error("Aucune discussion sélectionnée.")