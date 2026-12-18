""" Page de création d'une discussion """

###############     IMPORTS     ###############

# Import des librairies
from utils import *
from fonctions.creer_tab import creer_tab

###############     PAGE    ###############
col_gauche, col_centre, col_droite = st.columns([1,3,1])
with col_centre :
    st.markdown("<h1 style='text-align: center; '>Créer un nouveau tableau</h1>",unsafe_allow_html=True,)
    with st.form("my_form"):
        titre = st.text_input("Titre du PJL ou de la PPL", placeholder="exemple : PPL régime d'indemnisation des catastrophes naturelles")
        url_disc = st.text_input("Lien vers la page amendements", placeholder="exemple : https://www.senat.fr/amendements/commissions/2025-2026/689/liste_discussion.html")
        lien_dossier = st.text_input("Lien vers le dossier législatif", placeholder="exemple : https://www.senat.fr/dossier-legislatif/ppl23-612.html")
        lien_note = st.text_input("Lien vers le Google Doc de la note du groupe")
        submit = st.form_submit_button("Créer")

    if submit:
        with st.spinner("Création du tableau ..."):
            creer_tab(titre, url_disc, lien_dossier, lien_note)

    st.space("small")
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button("Voir la liste des tableaux déjà créés", width="content"):
            st.switch_page("pages/liste_discussions.py")