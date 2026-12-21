import streamlit as st

col_g, col_content, col_d = st.columns([2,8,1])
with col_content:
    with st.container(border=True, width=800, horizontal_alignment="center"):
        st.write("Bienvenue dans ce tutoriel")
        st.markdown("<h4>Créer un tableau</h4>", unsafe_allow_html=True)
        st.markdown("<h4>Modifier un tableau</h4>", unsafe_allow_html=True)
        st.markdown("<h4>Ajouter des annotations dans un tableau</h4>", unsafe_allow_html=True)
        st.markdown("<h4>Circuler dans un tableau</h4>", unsafe_allow_html=True)
        st.markdown("<h6>Pagination</h6>", unsafe_allow_html=True)
        st.markdown("<h6>Utiliser les ancres</h6>", unsafe_allow_html=True)
        st.markdown("<h6>Partager un lien en lecture seule</h6>", unsafe_allow_html=True)
        st.markdown("<h4>Exporter un tableau au format tableur ou PDF</h4>", unsafe_allow_html=True)