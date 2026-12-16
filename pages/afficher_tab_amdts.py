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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils import *
from fonctions.fonctions_tableau.fonctions_pages import afficher_pagination
from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_infos_disc,retrieve_info_articles, retrieve_tab_to_aff
from fonctions.fonctions_tableau.display_tab import display_titre_resume_article, display_vote, display_tab
from fonctions.fonctions_bdd.fonctions_sauvegarde import sauvegarder_modifications
from fonctions.fonctions_bdd.upsert_bdd import del_tab, modif_titre_disc
from pages.boutons_telechargement import afficher_boutons_download



@st.dialog("Modifier le tableau")
def modif_tab(search,lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion):
    with st.form("my_form"):
        st.text_input("Modifier le lien de la liste des amendements", value = lien_page_senat ,key = "modif-lien")
        st.write("En modifiant le lien, vous perdrez toutes données saisies (propositions de vote, objets, commentaires...)")
        new_titre = st.text_input("Modifier le titre du tableau", value = titre_discussion_court, key = "modif-titre")
        new_lien_dossier = st.text_input("Modifier le lien vers le dossier législatif", value = lien_dossier_discussion,key = "modif-lien-dossier-leg")
        new_lien_note = st.text_input("Modifier le lien vers la note de groupe", value = lien_note_discussion,key = "modif-lien-note")
        valider = st.form_submit_button("Valider les modifications")

    if valider :
        if new_titre : 
            modif_titre_disc(search, new_titre) 
        st.rerun()


@st.dialog("Voulez-vous vraiment supprimer ce tableau ?")
def del_tab_button(search):
    st.write("Les données saisies (propositions de vote, objets, commentaires...) seront entièrement perdues")
    with st.container(horizontal_alignment="center") : 
        if st.button("Conserver le tableau", type = "secondary"):
            st.rerun()
        if st.button("Supprimer le tableau", type = "primary"):
            print("suppression du tableau")
            del_tab(search)
            st.rerun()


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

    if df.empty:
        st.warning("Aucune donnée disponible pour cette discussion.")
        return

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
    color_status = "#347F76" if df_infos_disc["is_active"].iloc[0] == 1 else "c7c4bd"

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
        st.markdown(f"<div style='text-align:center;'><span style='text-align:center; background-color : {color_status}; padding:0.3rem 0.9rem; border-radius:999px; font-size: 20px;' width='200'>{status}</span></div>", unsafe_allow_html=True,)
    st.space("medium")

    # Boutons
    col_g,col_vide, col_d= st.columns([1,2,1])

    with col_g:
        if lien_page_senat:
            st.link_button("Lien vers la page du Sénat", lien_page_senat)
        if lien_dossier_discussion:
            st.link_button("Lien vers le dossier législatif",lien_dossier_discussion)
        if lien_note_discussion:
            st.link_button("Lien vers la note du groupe",lien_note_discussion)
        if st.button("Lien vers la version «sans édition possible»",width="content"):
            st.switch_page("pages/vue_seule_tab_amdts.py", query_params={"discussion_choisie": search})


    with col_d :
        if st.button("Modifier le tableau"):
            modif_tab(search, lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion)
        if st.button("Supprimer le tableau"):
            del_tab_button(search)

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

            if not est_article_add and df_by_bloc["is_last"].unique() == 1 :
                display_vote(False, dict_votes_articles, id_article, article, votes, id_partie)

        st.space("xlarge")

    afficher_pagination(page_actuelle, nb_pages, page_key, search, "bas")    

    ### Bouton de sauvegarde ###

    if st.button("Sauvegarder les modifications",type="primary"):
        succes = sauvegarder_modifications()
        if succes:
            st.success("Modifications enregistrées avec succès !")

    return (df, dict_votes_articles, dict_resumes, df_infos_disc)


############### LANCEMENT DE LA PAGE ###############
search = st.query_params.get("discussion_choisie")
page = st.query_params.get("page_choisie")
if search:
    df, dict_votes_articles, dict_resumes, df_infos_disc = afficher_page(search, page)
#    afficher_boutons_download(df, dict_votes_articles, dict_resumes, df_infos_disc)
else:
    st.error("Aucune discussion sélectionnée.")