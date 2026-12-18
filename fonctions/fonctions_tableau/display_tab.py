
import pandas as pd
import streamlit as st
from urllib.parse import urlsplit, urlunsplit, quote
from urllib.parse import urlencode
#from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, DataReturnMode
from fonctions.fonctions_tableau.fonctions_affichage import couleur_sort, couleur_parti, couleur_completion, couleur_ss_amdt

OPTIONS = [
    "🟢 Pour",
    "🟡 Plutôt pour",
    "🟠 Plutôt contre",
    "🔴 Contre",
    "⚪️ Abstention",
    "🔵 Selon débat"
]

def avec_libelle(url, libelle):
    p = urlsplit(url)
    sep = "&" if p.query else ""
    query = f"{p.query}{sep}lbl={quote(libelle, safe='')}"
    
    return urlunsplit((p.scheme, p.netloc, p.path, query, p.fragment))


def put_modifications_into_session_state(base, data_editor_key, row_ids_amdt):
    """Récupère les modifications du data_editor et les stocke par id_amdt."""

    ss = st.session_state
    pending = ss.setdefault("pending_amdt", {})
    state = ss.get(data_editor_key, {})

    for position, modifications in state.get("edited_rows", {}).items():

        position = int(position)

        if position >= len(row_ids_amdt):
            continue

        id_amdt = row_ids_amdt[position]

        if id_amdt is None:
            continue

        entree = pending.setdefault(id_amdt, {})

        for colonne, valeur in modifications.items():
            if colonne in ["objet", "com", "proposition_vote_amdt"]:
                entree[colonne] = valeur

def editeur_stable(df, base, **kwargs) -> pd.DataFrame:
    """ Data editor qui conserve les modifications par id_amdt. Les modifications non sauvegardées restent propres à la session de chaque utilisateur."""
    
    ss = st.session_state
    pending = ss.setdefault("pending_amdt", {})  # Initialiser un dict "pending_amdt" ou le récupère s'il existe

    # Identifiants dans l'ordre du tableau actuel
    row_ids = [None if pd.isna(id_amdt) else str(id_amdt) for id_amdt in df["id_amdt"].tolist()]

    # Détection des changements de lignes ou de leur ordre
    ids_key = f"ids_{base}"
    version_key = f"version_{base}"
    anciens_ids = ss.get(ids_key)

    if anciens_ids is not None and anciens_ids != row_ids:
        ss[version_key] = ss.get(version_key, 0) + 1

    ss[ids_key] = row_ids

    version = ss.get(version_key, 0)
    widget_key = f"editeur_{base}_{version}"

    # Réapplication des modifications non sauvegardées
    affiche = df.copy()

    for id_amdt, modifications in pending.items():
        masque = affiche["id_amdt"].astype("string") == id_amdt
        for colonne, valeur in modifications.items():
            if colonne in ["objet", "com", "proposition_vote_amdt"]:
                affiche.loc[masque, colonne] = valeur

    # Style du tableau
    style_fn = kwargs.pop("style_fn", None)

    if style_fn is not None:
        affiche = style_fn(affiche)

    # Affichage
    return st.data_editor(
        affiche,
        key=widget_key,
        on_change= put_modifications_into_session_state,
        args=(base, widget_key, row_ids),
        **kwargs
    )

def appliquer_style(df):
        return (
            df.style
            .map(couleur_sort, subset=["sort"])
            .map(couleur_parti, subset=["nom_groupe"])
            .map(couleur_completion, subset=["objet"])
            .map(couleur_ss_amdt, subset=["amdt"])
        )

def display_tab(df: pd.DataFrame, article: str, id_partie: str) -> pd.DataFrame:

    st.markdown(
    """<style>div[data-testid="stDataEditor"] [role="gridcell"] {
        padding: 8px 5px !important;}</style>""",
    unsafe_allow_html=True,)
    
    row_height = 75 #get_row_height(df_by_article,{"objet": 200, "com": 200})
    hauteur_tab = 35 + len(df) * row_height + 3
    df["article_lien_cliquable"] = [avec_libelle(u, l) for u, l in zip(df["lien_article"], df["abrev"])]
    df["amdt_lien_cliquable"] = [avec_libelle(u, l) for u, l in zip(df["lien_amdt"], df["amdt"])]

    
    df_edite = editeur_stable(df,
                            width="stretch",
                            base=f"{id_partie}_{article}",
                            style_fn= appliquer_style,
                            row_height=row_height,
                            column_order=["article_lien_cliquable","amdt_lien_cliquable","nom_groupe","objet", "com", "avis_com","avis_gouv","proposition_vote_amdt","sort"],
                            column_config={
                                    "article_lien_cliquable": st.column_config.LinkColumn("Article", display_text=r"[?&]lbl=([^&#]*)", width=80),
                                    "amdt_lien_cliquable": st.column_config.LinkColumn("Amdt", display_text=r"[?&]lbl=([^&#]*)", width=80),
                                    "nom_groupe": st.column_config.TextColumn("Auteur·rice",width=80),
                                    "objet": st.column_config.TextColumn("Objet", width= 450),
                                    "com": st.column_config.TextColumn("Com", width= 350),
                                    "avis_gouv": st.column_config.TextColumn("Avis gouv",width = 90),
                                    "avis_com": st.column_config.TextColumn("Avis com",width= 90),
                                    "proposition_vote_amdt": st.column_config.SelectboxColumn("Prop. vote",options=OPTIONS,width= 120),
                                    "sort": st.column_config.TextColumn("Sort",width= 70),},
                            disabled=["article_lien_cliquable","amdt_lien_cliquable","amdt","lien_amdt","nom_groupe","avis_gouv","avis_com","sort"],
                            hide_index=True,
                            height=hauteur_tab,)

    return(df_edite)

def synchroniser_vote(id_article, key_source, toutes_les_cles):
    """ Synchronise les selectbox d'un même article."""
    nouvelle_valeur = st.session_state[key_source]

    st.session_state[f"vote_commun_{id_article}"] = nouvelle_valeur

    for key in toutes_les_cles:
        if key != key_source:
            st.session_state[key] = nouvelle_valeur

def display_vote(est_additionnel: bool, dict_votes_articles: dict, id_article: str, article: str, votes: dict, id_partie: str):

    if not est_additionnel:
        id_article = str(id_article)
        id_partie = str(id_partie)

        col_vote, col_droite = st.columns(2)

        with col_vote:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(horizontal=True, width= "content"):
                    st.write(f"Vote sur {article}")

                # Une clé distincte par occurrence
                key = f"vote_{id_article}_{id_partie}"

                # Clés communes
                vote_commun_key = f"vote_commun_{id_article}"
                db_key = f"dernier_vote_db_{id_article}"
                cles_key = f"cles_vote_{id_article}"

                # Valeur enregistrée dans SQLite
                vote_db = dict_votes_articles.get(id_article)

                # Initialisation de la liste des widgets
                if cles_key not in st.session_state:
                    st.session_state[cles_key] = []

                # Initialisation ou actualisation du vote commun
                if vote_commun_key not in st.session_state:
                    st.session_state[vote_commun_key] = vote_db
                    st.session_state[db_key] = vote_db

                else:
                    ancien_vote_db = st.session_state.get(
                        db_key, vote_db
                    )

                    vote_local = st.session_state[vote_commun_key]

                    # Actualisation depuis SQLite uniquement si
                    # aucune modification locale n'est en attente
                    if vote_local == ancien_vote_db:
                        st.session_state[vote_commun_key] = vote_db

                    st.session_state[db_key] = vote_db

                # Enregistrement de cette occurrence
                if key not in st.session_state[cles_key]:
                    st.session_state[cles_key].append(key)

                # Initialisation avant création du widget
                if key not in st.session_state:
                    st.session_state[key] = st.session_state[
                        vote_commun_key
                    ]

                votes[id_article] = st.selectbox(
                    f"vote-{id_article}-{id_partie}",
                    OPTIONS,
                    index=None,
                    placeholder="Sélectionner un vote",
                    key=key,
                    label_visibility="collapsed",
                    on_change=synchroniser_vote,
                    args=(
                        id_article,
                        key,
                        st.session_state[cles_key].copy()
                    )
                )

                # Valeur commune destinée à la sauvegarde
                votes[id_article] = st.session_state[vote_commun_key]

def synchroniser_resume(id_article, key_source, toutes_les_cles):
    nouvelle_valeur = st.session_state[key_source]

    st.session_state[f"resume_commun_{id_article}"] = nouvelle_valeur

    # Sauvegarde persistante de la modification
    st.session_state.setdefault("pending_resumes", {})
    st.session_state["pending_resumes"][id_article] = nouvelle_valeur

    for key in toutes_les_cles:
        if key != key_source:
            st.session_state[key] = nouvelle_valeur


def display_titre_resume_article(id_article: str, article: str, id_partie: str, id_bloc : str, dict_resumes: dict, resumes: dict, page_actuelle : str, search : str):
    id_article = str(id_article)
    id_partie = str(id_partie)

    # Clé unique pour chaque occurrence
    key = f"resum_{id_article}_{id_partie}"

    # Clés communes à toutes les occurrences
    resume_commun_key = f"resume_commun_{id_article}"
    db_key = f"dernier_resume_db_{id_article}"
    cles_key = f"cles_resume_{id_article}"

    # Récupération du résumé depuis SQLite
    resume_db = dict_resumes.get(id_article)

    if resume_db is None or pd.isna(resume_db):
        resume_db = ""
    else:
        resume_db = str(resume_db)

    # Initialisation de la liste des widgets
    if cles_key not in st.session_state:
        st.session_state[cles_key] = []

    # Initialisation du résumé commun
    if resume_commun_key not in st.session_state:
        st.session_state[resume_commun_key] = resume_db
        st.session_state[db_key] = resume_db

    else:
        ancien_resume_db = st.session_state.get(db_key, resume_db)
        resume_local = st.session_state[resume_commun_key]

        # Actualisation depuis SQLite uniquement si aucune
        # modification locale n'est en attente
        if resume_local == ancien_resume_db and resume_db != ancien_resume_db:
            st.session_state[resume_commun_key] = resume_db

        st.session_state[db_key] = resume_db

    # Enregistrement de cette occurrence
    if key not in st.session_state[cles_key]:
        st.session_state[cles_key].append(key)

    # Initialisation du widget avant sa création
    if key not in st.session_state:
        st.session_state[key] = st.session_state[resume_commun_key]

    # Titre et champ de résumé
    with st.container(
        horizontal=True,
        horizontal_alignment="center",
        vertical_alignment="center"
    ):

        div_id = f"bloc-{id_bloc}"
        #anchor_link = f"?discussion_choisie={search}&page-choisie={page_actuelle}"

        st.markdown(
            f"""
            <div id="{div_id}" class="titre-article"
                style="display:flex; align-items:center; gap:8px;
                        font-size:24px; font-weight:600; margin:0; padding:0;">
                <a class="ancre" href=#{div_id}>{article}</a>
            </div>
            """,unsafe_allow_html=True)

        resumes[id_article] = st.text_input(
            key=key,
            label="Résumé",
            label_visibility="collapsed",
            placeholder="Tapez ici le résumé de l'article",
            on_change=synchroniser_resume,
            args=(
                id_article,
                key,
                st.session_state[cles_key].copy()
            )
        )

    # Valeur commune disponible pour la sauvegarde
    resumes[id_article] = st.session_state[resume_commun_key]


def display_titre_resume_fixe(id_article: str, article: str, id_partie: str, id_bloc : str, dict_resumes: dict, resumes: dict, page_actuelle : str, search : str):
    id_article = str(id_article)
    id_partie = str(id_partie)

    # Récupération du résumé depuis SQLite
    resume_db = dict_resumes.get(id_article)

    if resume_db is None or pd.isna(resume_db):
        resume_db = ""
    else:
        resume_db = str(resume_db)

    div_id = f"bloc-{id_bloc}"
    div_id_resume = f"bloc-resume-{id_bloc}"

    # Titre et champ de résumé
    with st.container(horizontal=True, vertical_alignment="center",horizontal_alignment="left"):
        st.markdown(
            f"""
            <div id="{div_id}" class="titre-article"
                style="display:flex; align-items:center; gap:8px;
                        font-size:24px; font-weight:600; margin:0; padding:0;">
                <a class="ancre" href=#{div_id}>{article} :</a>
            </div>
            """, unsafe_allow_html=True)
        if pd.isna(dict_resumes[id_article]) or dict_resumes[id_article] == "" :
            st.markdown(f"""<div id="{div_id_resume} style="display:flex; align-items:center; gap:8px;margin:0; padding:0;>Pas de résumé défini sur cet article</div>
                        """, unsafe_allow_html=True)
        else : 
            st.markdown(f"""<div id="{div_id_resume} style="display:flex; align-items:center; gap:8px;margin:0; padding:0;>{dict_resumes[id_article]}</div>
            """, unsafe_allow_html=True)

def display_tab_fixe(df: pd.DataFrame, article: str, id_partie: str) -> pd.DataFrame:
    st.markdown(
    """<style>div[data-testid="stDataEditor"] [role="gridcell"] {
        padding: 8px 5px !important;}</style>""",
    unsafe_allow_html=True,)
    
    row_height = 75 #get_row_height(df_by_article,{"objet": 200, "com": 200})
    hauteur_tab = 35 + len(df) * row_height + 3
    df["article_lien_cliquable"] = [avec_libelle(u, l) for u, l in zip(df["lien_article"], df["abrev"])]
    df["amdt_lien_cliquable"] = [avec_libelle(u, l) for u, l in zip(df["lien_amdt"], df["amdt"])]

    
    df_edite = editeur_stable(df,
                            width="stretch",
                            base=f"{id_partie}_{article}",
                            style_fn= appliquer_style,
                            row_height=row_height,
                            column_order=["article_lien_cliquable","amdt_lien_cliquable","nom_groupe","objet", "com", "avis_com","avis_gouv","proposition_vote_amdt","sort"],
                            column_config={
                                    "article_lien_cliquable": st.column_config.LinkColumn("Article", display_text=r"[?&]lbl=([^&#]*)", width=80),
                                    "amdt_lien_cliquable": st.column_config.LinkColumn("Amdt", display_text=r"[?&]lbl=([^&#]*)", width=80),
                                    "nom_groupe": st.column_config.TextColumn("Auteur·rice",width=80),
                                    "objet": st.column_config.TextColumn("Objet", width= 450),
                                    "com": st.column_config.TextColumn("Com", width= 350),
                                    "avis_gouv": st.column_config.TextColumn("Avis gouv",width = 90),
                                    "avis_com": st.column_config.TextColumn("Avis com",width= 90),
                                    "proposition_vote_amdt": st.column_config.SelectboxColumn("Prop. vote",options=OPTIONS,width= 120),
                                    "sort": st.column_config.TextColumn("Sort",width= 70),},
                            disabled=["article_lien_cliquable","amdt_lien_cliquable","amdt","lien_amdt","nom_groupe","avis_gouv","avis_com","sort", "objet", "com", "proposition_vote_amdt"],
                            hide_index=True,
                            height=hauteur_tab,)

    return(df_edite)

def display_vote_fixe(est_additionnel: bool, dict_votes_articles: dict, id_article: str, article: str, votes: dict, id_partie: str):
    if not est_additionnel:
        id_article = str(id_article)
        id_partie = str(id_partie)

        col_vote, col_droite = st.columns(2)

        with col_vote:
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(horizontal=True, width= "content"):
                    st.write(f"Vote sur {article} : ")

                    # Valeur enregistrée dans SQLite
                    vote_db = dict_votes_articles.get(id_article)
                    if pd.isna(vote_db) or vote_db == "" :
                        st.write("Pas de vote défini sur cet article")
                    else : 
                        st.write(vote_db)
    else : 
        print("Pas de vote car art additionnel")
