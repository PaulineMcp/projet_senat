import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_tab_to_aff
import streamlit as st
from fonctions.fonctions_pdf.pdf_generation import generer_content, generer_pdf
from fonctions.fonctions_scrapping_cleaning.fonctions_cleaning import get_info_from_id, get_session
from fonctions.fonctions_scrapping_cleaning.fonctions_checking import url_valide, disc_already_exist, is_not_google_doc
from fonctions.fonctions_scrapping_cleaning.fonctions_scrapping import check_url
import pandas as pd
from fonctions.fonctions_bdd.upsert_bdd import del_tab, modif_titre_disc, update_lien_dossier, update_lien_note
from fonctions.creer_tab import creer_tab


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

    with st.container(horizontal=True):
        if st.button("Télécharger en pdf", key="ouvrir_export_pdf") : 
            st.session_state.afficher_export_pdf = True

        if st.session_state.afficher_export_pdf:      
            with st.spinner("Chargement..."):
                    st.markdown(":")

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

                    st.markdown("ou")

                    if st.button("Sélectionner les parties à exporter"):
                            st.session_state.afficher_articles_export_pdf = True

    if (st.session_state.afficher_articles_export_pdf and st.session_state.partie_selectionnee is None):
        with st.container(border = True):
            parties = df[["id_partie","titre_partie"]].dropna().drop_duplicates(subset=["id_partie","titre_partie"])
            for id_partie, titre_partie in parties.itertuples(index=False, name=None):
                if st.button(titre_partie, key=f"partie_{id_partie}"):
                    st.session_state.partie_selectionnee = id_partie
                    st.session_state.articles_selectionnes = []
                    articles_in_partie = df[df["id_partie"] == st.session_state.partie_selectionnee][["id_article", "article"]].dropna().drop_duplicates()
                    articles_selectionnes = []
                    with st.container(horizontal=True):
                        for id_article, article in  articles_in_partie.itertuples(index = None, name = None) :
                            if st.checkbox(article, key={id_article}) :
                                articles_selectionnes.append(id_article)
                                st.session_state.articles_selectionnes = articles_selectionnes
      
                    st.download_button(
                        label="Télécharger la sélection",
                        type = "primary",
                        data= generer_pdf(generer_content(df, dict_votes_articles, dict_resumes, df_infos_disc)),
                        file_name="tableau.pdf",
                        mime="application/pdf",
                        icon=":material/download:")

def afficher_boutons_liens(search : str, lien_page_senat : str, lien_dossier_discussion : str, lien_note_discussion = None):
        if lien_page_senat:
            st.link_button("Lien vers la page du Sénat", lien_page_senat)
        if lien_dossier_discussion:
            st.link_button("Lien vers le dossier législatif",lien_dossier_discussion)
        if lien_note_discussion:
            st.link_button("Lien vers la note du groupe",lien_note_discussion)
        if st.button("Lien vers la version «sans édition possible»",width="content"):
            st.switch_page("pages/vue_seule_tab.py", query_params={"discussion_choisie": search})

@st.dialog("Modifier le tableau", width="medium")
def modif_tab(search,lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion):

    erreurs = []

    with st.form("my_form"):
        st.markdown("""<div>
                            <div>Modifier le lien des amendements</div>
                            <div style='font-size: 14px; color: #303030;'>(En modifiant ce lien, vous perdrez toutes données saisies : propositions de vote, objets, commentaires...)</div>
                       </div>""", unsafe_allow_html=True)
        new_lien_disc = st.text_input(label = "Modifier le lien", value = lien_page_senat ,key = "modif-lien", label_visibility = "collapsed")
        new_titre = st.text_input("Modifier le titre du tableau", value = titre_discussion_court, key = "modif-titre")
        new_lien_dossier = st.text_input("Modifier le lien vers le dossier législatif", value = lien_dossier_discussion,key = "modif-lien-dossier-leg")
        new_lien_note = st.text_input("Modifier le lien vers la note de groupe", value = lien_note_discussion,key = "modif-lien-note")
        valider = st.form_submit_button("Valider les modifications")

    if valider :
        if new_lien_disc != lien_page_senat :
            if url_valide(new_lien_disc) == False :
                st.error("Le lien de la page des amendements est incorrect. Vérifiez le lien")
                st.stop()
            elif check_url(new_lien_disc) != 200:
                st.error("L'accès à la page des amendements n'est pas possible. Vérifiez le lien")
                st.stop()
            elif disc_already_exist(new_lien_disc) == True :
                st.error("Ce tableau existe déjà")
                st.stop()

            else : 
                with st.spinner("Calcul du tableau avec les nouveaux amendements..."):
                    del_tab(search)
                    creer_tab(new_titre, new_lien_disc, new_lien_dossier, new_lien_note)
                    st.query_params["discussion_choisie"] = search
                    st.query_params["page_choisie"] = "1"
                    st.rerun() # souci ici
        if new_titre != titre_discussion_court :
            com_seance = get_info_from_id(search, "com_seance")
            lecture = get_info_from_id(search, "lecture")
            session = get_session(get_info_from_id(search, "url_disc"))
            new_titre_long = (new_titre + " - " + com_seance + " - " + lecture + " - " + session)
            print(new_titre)
            print(new_titre_long)
            modif_titre_disc(search, new_titre, new_titre_long)

        if new_lien_dossier != lien_dossier_discussion :
            update_lien_dossier(search, new_lien_dossier)

        if new_lien_note != lien_note_discussion :
            if is_not_google_doc(new_lien_note):
                st.error("La note n'est pas un Google Doc")
                st.stop()
            update_lien_note(search, new_lien_note)
        st.rerun()
            
@st.dialog("Voulez-vous vraiment supprimer ce tableau ?")
def del_tab_button(search):
    st.write("Les données saisies (propositions de vote, objets, commentaires...) seront entièrement perdues")
    with st.container(horizontal_alignment="center") : 
        if st.button("Conserver le tableau", type = "secondary"):
            st.rerun()
        if st.button("Supprimer le tableau", type = "primary"):
            del_tab(search)
            st.switch_page("pages/liste_discussions.py")

def afficher_boutons_del_modif(search, lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion = None):
        if st.button("Modifier le tableau"):
            modif_tab(search, lien_page_senat, titre_discussion_court, lien_dossier_discussion, lien_note_discussion)
        if st.button("Supprimer le tableau"):
            del_tab_button(search)