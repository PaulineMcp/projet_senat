import streamlit as st
import math
import pandas as pd
import re
import numpy as np

#def afficher_pagination(page_actuelle, nb_pages, page_key, search, position):
#
#    with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
#        for n in range(1, nb_pages + 1):
#            if st.button(str(n), key=f"page-{search}-{position}-{n}", type="primary" if page_actuelle == n else "secondary"):
#                st.session_state[page_key] = n
#                st.rerun()

def afficher_pagination(page_actuelle, nb_pages, page_key, search, position):
    with st.container(horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
        for n in range(1, nb_pages + 1):
            if st.button(str(n), key=f"page-{search}-{position}-{n}",
                         type="primary" if page_actuelle == n else "secondary"):
                st.session_state[page_key] = n
                if position == "bas":
                    st.session_state["scroll_haut"] = True
                st.rerun()

def get_nb_pages(nb_bloc: int) -> int:
    """Calcule le nombre de pages avec 5 blocs par page."""

    if nb_bloc <= 0:
        return 0

    return math.ceil(nb_bloc / 5)

#def get_borne_min(page: int) -> int:
#    """Retourne le premier numéro de bloc global de la page."""
#    borne_min = ((page - 1) * 5) + 1
#    if borne_min == 1:
#        borne_min = -1
#    return borne_min

#def get_borne_max(borne_min : int) -> int :
#    if borne_min == -1:
#        borne_max = 5
#    else :
#        borne_max = borne_min + 4
#    return(borne_max)

def extract_digits(txt: str) -> int | None:
    """Extraire les chiffres d'un id_article"""
    if txt.endswith("--1"):
        digits = -1
    else:
        match = re.search(r"\d+", txt)
        if not match:
            digits = None
        else:
            digits = int(match.group())
    return digits


### Fonctions de propagation
multiplicatifs = ["b", "t", "qt"]

def dernier_de(n, articles):
    """Dernier article (dans l'ordre) portant le numéro n : addap2b > 2b > addap2 > 2"""
    for m in reversed(multiplicatifs):
        if f"addap{n}{m}" in articles:
            return f"addap{n}{m}"
        if f"{n}{m}" in articles:
            return f"{n}{m}"
    if f"addap{n}" in articles:
        return f"addap{n}"
    return str(n)

def find_prev_article(id_article: str, id_disc: str, df: pd.DataFrame):

    articles = []
    for article in df["id_article"].drop_duplicates().astype(str):
        num_article = article.replace(f"{id_disc}-", "")
        articles.append(num_article)

    digit_article = extract_digits(id_article.replace(id_disc,""))
    print(digit_article)

    if digit_article is None:
        return None
    if digit_article <= 0:
        return(f"{id_disc}--1")

    if "addap" in id_article:
        # addapX se place juste après X (ou Xb, Xt...) : le précédent est l'article lui-même
        prev_article = id_article.replace("addap", "")
        

    elif "addav" in id_article:
        # addavX se place juste avant X : le précédent est le dernier article de X-1
        prev_article = f"{id_disc}-{dernier_de(digit_article - 1, articles)}"

    elif (multiplicatif := next((m for m in multiplicatifs if m in id_article), None)) is not None:  # bis, ter, quater...
        idx = multiplicatifs.index(multiplicatif)
        prev_multiplicatif = multiplicatifs[idx - 1] if idx > 0 else ""
        if f"addap{digit_article}" in articles:
            prev_article = f"{id_disc}-addap{digit_article}"
        else : 
            base = f"{id_disc}-{digit_article}{prev_multiplicatif}"
            prev_article = f"addap{base}" if f"addap{base}" in articles else base

    else:  # cas d'un article principal simple
        if f"addav{digit_article}" in articles:
            prev_article = f"{id_disc}-addav{digit_article}"
        else:
            prev_article = f"{id_disc}-{dernier_de(digit_article - 1, articles)}"

    return(f"{prev_article}")



def find_max_prev(df, id_disc, id_prev_article):

    # gestion du 0 et des motions etc 
    print("ID recherché :", repr(id_prev_article))
    #print("Type ID recherché :", type(id_prev_article))

    #print("Type colonne :", df["id_article"].dtype)

    #print("Quelques ID présents :")
    #print([repr(x) for x in df["id_article"].unique()[:10]])

    print("Correspondances exactes :")
    print(df["id_article"].eq(id_prev_article).sum())

    #if df[df["id_article"] == id_prev_article].empty :
    #    print("avec ce filtre sur id article : df vide")
    #else : 
    #    print("avec ce filtre sur id article df contient des lignes")

    #if df[df["ordre_partie"] == 1].empty :
    #    print("avec ce filtre sur id partie : df vide")
    #else : 
    #    print("avec ce filtre sur id partie df contient des lignes")

    if df[(df["id_article"] == id_prev_article) & (df["ordre_partie"] == 1)].empty :
        print("avec ce filtre le df est empty")

    if not df[(df["id_article"] == id_prev_article) & (df["ordre_partie"] == 1)&(df["ordre_examen_in_partie"].notna())].empty:
        print("valeurs dans le df donc on le filtre")
        filtered_df = df[(df["id_article"] == id_prev_article) & (df["ordre_partie"] == 1) & (df["ordre_examen_in_partie"].notna())]
        max = filtered_df["ordre_examen_in_partie"].max()
        print(max)
        return(max)
    else :
        print("faut aller cherche dans l'article encore avant")
        new_id_prev_article = find_prev_article(id_prev_article, id_disc, df)
        print(f"on cherche avant sur {id_prev_article}")
        if new_id_prev_article is None:
            return np.nan
        return find_max_prev(df, id_disc, new_id_prev_article)


#print(find_prev_article("2024-2025-SCE-62-2", "2024-2025-SCE-62", df_test))
#print(find_prev_article("2024-2025-SCE-62-2", "2024-2025-SCE-62", df_test))
#print(find_max_prev(df_test, "2024-2025-SCE-62",find_prev_article("2024-2025-SCE-62-6", "2024-2025-SCE-62", df_test) ))





def valeurs_identiques(a, b):
    """Compare deux valeurs scalaires en tenant compte des valeurs nulles."""

    try:
        a_est_null = pd.isna(a)
        b_est_null = pd.isna(b)

        if a_est_null and b_est_null:
            return True

        if a_est_null or b_est_null:
            return False

    except (TypeError, ValueError):
        pass

    return a == b
