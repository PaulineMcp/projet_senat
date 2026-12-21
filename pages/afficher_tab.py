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
import pandas as pd
from pathlib import Path
from st_aggrid import AgGrid, GridOptionsBuilder

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils import *
from fonctions.fonctions_tableau.fonctions_pages import afficher_pagination
from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_infos_disc,retrieve_info_articles, retrieve_tab_to_aff
from fonctions.fonctions_tableau.display_tab import display_titre_resume_article, display_vote, display_tab
from fonctions.fonctions_bdd.fonctions_sauvegarde import sauvegarder_modifications

from pages.boutons_telechargement import afficher_boutons_download, afficher_boutons_liens, afficher_boutons_del_modif

OPTIONS = [
    "🟢 Pour",
    "🟡 Plutôt pour",
    "🟠 Plutôt contre",
    "🔴 Contre",
    "⚪️ Abstention",
    "🔵 Selon débat"
]

#@st.fragment(run_every="1800s")
def afficher_page(search, page):

    if st.session_state.pop("scroll_haut", False):
        st.iframe(
            """
            <script>
            const doc = window.parent.document;
            const main = doc.querySelector('[data-testid="stMain"]')
                        || doc.querySelector('[data-testid="stAppViewContainer"]')
                        || doc.querySelector('section.main');
            if (main) main.scrollTo({top: 0, behavior: 'smooth'});
            window.parent.scrollTo({top: 0, behavior: 'smooth'});
            </script>
            """,
            height=1,
        )

    # Récupérer les données
    df = retrieve_tab_to_aff(search)
    df["nom_groupe"] = df["nom_groupe"].fillna(df["auteur"])
    df = df.sort_values(["rank_bloc", "ordre_examen"])
    df.to_csv("df_pour_export.csv")

    if df.empty:
        st.warning("Aucune donnée disponible pour cette discussion.")
        return

    #df pour export csv et pdf
    df_export = df[
    (df["is_active_partie"] == 1)
    & (df["is_active_bloc"] == 1)
    & (df["is_active_amdt"] == 1)
]

    # Récupérer les infos du tableau
    df_infos_disc = retrieve_infos_disc(search)
    if df_infos_disc.empty:
        st.error("Impossible de récupérer les informations de la discussion.")
        return

    titre_discussion = (df_infos_disc["titre_disc_long"].iloc[0])
    titre_discussion_court = (df_infos_disc["titre_disc"].iloc[0])
    lien_dossier_discussion = (df_infos_disc["lien_dossier"].iloc[0])
    lien_note_discussion = (df_infos_disc["lien_note"].iloc[0])
    lien_page_senat = (df_infos_disc["url_disc"].iloc[0])
    titre_partie = ""
    status = "Actif" if df_infos_disc["is_active"].iloc[0] == 1 else "Archivé"
    color_status = "#347F76" if df_infos_disc["is_active"].iloc[0] == 1 else "#919191"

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
    st.markdown("""<style>html {scroll-behavior: smooth;}.titre-article {scroll-margin-top: 20px;}</style> """,unsafe_allow_html=True)
    with st.container(horizontal_alignment="center"):
        st.markdown(f"<h1 style='text-align:center;'>Amendements liés au {titre_discussion}</h1>",unsafe_allow_html=True)
        st.markdown(f"<div style='text-align:center;'><span style='text-align:center; background-color : {color_status}; padding:0.3rem 0.9rem; border-radius:999px; font-size: 20px;' width='200'>{status}</span></div>", unsafe_allow_html=True)
    st.space("medium")

    # Boutons
    with st.container(horizontal=True,horizontal_alignment="distribute"):
        with st.container(horizontal_alignment="left", width="content"): 
            afficher_boutons_liens(search, lien_page_senat, lien_dossier_discussion, lien_note_discussion)

        with st.container(horizontal_alignment="right", width="content"):
            afficher_boutons_del_modif(search, lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion)

    st.space("medium")
    
    # Pagination
    nb_pages = df["page"].max()
    page_url = st.query_params.get("page_choisie")
    page_key = f"page_actuelle_{search}"
    
    if page_key not in st.session_state: # si besoin, on crée la clé
        try :
            st.session_state[page_key] = int(page_url)
        except (TypeError, ValueError) :
            st.session_state[page_key] = 1
    st.session_state[page_key] = min(max(1, st.session_state[page_key]),nb_pages) # écrétage
    page_actuelle = st.session_state[page_key]
    st.query_params["page_choisie"] = str(page_actuelle) # écriture dans l'url

    # Boutons de pagination
    with st.container(horizontal=True,horizontal_alignment="center",vertical_alignment="center"):
        afficher_pagination(page_actuelle, nb_pages, page_key, search, "haut")

    # Affichage
    df = df[df["page"] == page_actuelle]
    df = df[df["is_active_partie"] == 1]
    df_page = df[df["is_active_bloc"] == 1]
    st.header(titre_partie)

    blocs = df_page["id_bloc"].unique()

    for id_bloc in blocs:

        df_by_bloc = df_page[(df_page["id_bloc"] == id_bloc) ]
        df_by_bloc = df_by_bloc[(df_by_bloc["is_active_amdt"] == 1) | (df_by_bloc["is_active_amdt"].isna())].reset_index(drop=True)

        new_titre_partie = df_by_bloc["titre_partie"].iloc[0]
        id_partie = df_by_bloc["id_partie"].unique()[0]
        if new_titre_partie != titre_partie : 
            titre_partie = new_titre_partie
            st.header(titre_partie)

        id_article = df_by_bloc["id_article"].iloc[0]
        article = df_by_bloc["article"].iloc[0]
        lien_article = df_by_bloc["lien_article"].iloc[0]

        # Afficher titre de l'article et son résumé (et si besoin le vote)
        display_titre_resume_article(id_article, article, id_partie, id_bloc, dict_resumes, resumes, page_actuelle, search)
        est_article_add = "add" in str(article).lower()

        if df_by_bloc["id_amdt"].isna().all(): # cas article sans amdt actif
            with st.container(horizontal=True) :
                st.write("Pas d'amendement sur cet article : ")
                st.markdown(f"<a href='{lien_article}'>Lien vers le texte</a>", unsafe_allow_html=True)
            
            if not est_article_add : # si pas additionnel : affiche le vote
                display_vote(False, dict_votes_articles, id_article, article, votes, id_partie)

        else:  # s'il y a des amdts actifs 
            display_tab(df_by_bloc, article, id_partie)

            ### TEST AVEC AGGRID
            #df_aggrid = df_by_bloc[["article_lien_cliquable", "amdt_lien_cliquable", "nom_groupe","objet","com","avis_gouv","avis_com","proposition_vote_amdt","sort"]]
            #gb = GridOptionsBuilder.from_dataframe(df_aggrid)
            #gb.configure_column("proposition_vote_amdt",
            #                        editable=True,
            #                        cellEditor="agSelectCellEditor",
            #                        cellEditorParams={"values": OPTIONS},)
            #gb.configure_grid_options(domLayout="autoHeight")
            #gb.configure_default_column(wrapText=True,
            #                            autoHeight=True,
            #                            editable = True,
            #                            cellEditor="agLargeTextCellEditor",
            #                            cellEditorPopup=True,
            #                            cellEditorParams={"maxLength": 2000, "rows": 8, "cols": 60},)
            #AgGrid(df_aggrid, gridOptions=gb.build(), fit_columns_on_grid_load=True)

            ###########

            if not est_article_add and df_by_bloc["is_last"].unique() == 1 :
                display_vote(False, dict_votes_articles, id_article, article, votes, id_partie)

        st.space("xlarge")

    afficher_pagination(page_actuelle, nb_pages, page_key, search, "bas")    

    ### Bouton de sauvegarde ###

    if st.button("Sauvegarder les modifications",type="primary"):
        succes = sauvegarder_modifications()
        if succes:
            st.success("Modifications enregistrées avec succès !")

    return (df, dict_votes_articles, dict_resumes, df_infos_disc, df_export)

############### LANCEMENT DE LA PAGE ###############
search = st.query_params.get("discussion_choisie")
page = st.query_params.get("page_choisie")
if search:
    df, dict_votes_articles, dict_resumes, df_infos_disc, df_export = afficher_page(search, page)
    afficher_boutons_download(df_export, dict_votes_articles, dict_resumes, df_infos_disc)
else:
    st.error("Aucune discussion sélectionnée.")