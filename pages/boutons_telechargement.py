from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_tab_to_aff
import streamlit as st
from fonctions.fonctions_pdf.exports import exporter_csv
from fonctions.fonctions_pdf.pdf_generation import generer_content, generer_pdf
import pandas as pd


#def afficher_boutons_download(search : str):

def afficher_boutons_download(df, dict_votes_articles, dict_resumes, df_infos_disc):

    # CSV
    st.download_button(
        label="Télécharger en CSV",
        data = df.to_csv(),
        file_name="tableau.csv",
        mime="text/csv",
        icon=":material/download:")

    # PDF
    # Initialisation du session state
    if "afficher_export_pdf" not in st.session_state:
        st.session_state.afficher_export_pdf = False

    if "afficher_articles_export_pdf" not in st.session_state:
        st.session_state.afficher_articles_export_pdf = False

    if "partie_selectionnee" not in st.session_state:
        st.session_state.partie_selectionnee = None

    if "articles_selectionnes" not in st.session_state:
        st.session_state.articles_selectionnes = []


    if st.button("Télécharger en pdf", key="ouvrir_export_pdf") : 
        st.session_state.afficher_export_pdf = True

    if st.session_state.afficher_export_pdf:      

        with st.container(horizontal=True) :
            try:
                contenu = generer_content(df, dict_votes_articles, dict_resumes, df_infos_disc)
                content = generer_pdf(contenu)

                st.download_button(
                    "Télécharger tous les articles",
                    data=content,
                    file_name="tableau.pdf",
                    mime="application/pdf",
                    icon=":material/download:")

            except Exception as e:
                st.error(f"Erreur lors de la génération du PDF : {e}")

            if st.button("Sélectionner les parties à exporter"):
                    st.session_state.afficher_articles_export_pdf = True

            if (st.session_state.afficher_articles_export_pdf and st.session_state.partie_selectionnee is None):
                with st.container(horizontal=True):
                    parties = df[["id_partie","titre_partie"]].dropna().drop_duplicates(subset=["id_partie","titre_partie"])
                    for id_partie, titre_partie in parties.itertuples(index=False, name=None):
                        if st.button(titre_partie, key=f"partie_{id_partie}"):
                            st.session_state.partie_selectionnee = id_partie
                            st.session_state.articles_selectionnes = []
    #                        st.rerun()

            if st.session_state.partie_selectionnee is not None:
                articles_in_partie = df[df["id_partie"] == st.session_state.partie_selectionnee][["id_article", "article"]].dropna().drop_duplicates()
                articles_selectionnes = []
                for id_article, article in  articles_in_partie.itertuples(index = None, name = None) :
                    if st.checkbox(article, key={id_article}) :
                        articles_selectionnes.append(id_article)
                st.session_state.articles_selectionnes = articles_selectionnes        

                st.download_button(
                    label="Télécharger la sélection",
                    data= generer_pdf(generer_content(df, dict_votes_articles, dict_resumes, df_infos_disc)),
                    file_name="tableau.pdf",
                    mime="application/pdf",
                    icon=":material/download:")