import pandas as pd
import re
import numpy as np

multiplicatifs = ["b", "t", "qt", "qq", "sx", "sp", "oc", "nn", "dc" ]

def find_max_prev(df, id_disc, id_prev_article):

    if not df[(df["id_article"] == id_prev_article) & (df["id_partie"] == f"{id_disc}-p1")&(df["rank_bloc"].notna())].empty:
        filtered_df = df[(df["id_article"] == id_prev_article) & (df["id_partie"] == f"{id_disc}-p1") & (df["rank_bloc"].notna())]
        max = filtered_df["rank_bloc"].max()
        return(max)
    else :
        new_id_prev_article = find_prev_article(id_prev_article, id_disc, df)
        if new_id_prev_article is None: # cad en début de partie (donc ici en partie 1) 
            return np.nan
        return find_max_prev(df, id_disc, new_id_prev_article)

def ordre_av_ap(article):
    if "addap" in article:
        return 3
    elif "addav" in article:
        return 1
    elif re.search(r"\d+E[A-Z]$", article):
        return 4
    else:
        return 0

def ordre_multiplicatif(id_article) :
    if "b" in id_article :
        return 1
    elif "qt" in id_article :
        return 3 
    elif "t" in id_article : # t après qt pour pas que t soit attrapé dans qt
        return 2
    elif "qq" in id_article :
        return 4 
    elif "sx" in id_article :
        return 5
    elif "sp" in id_article :
        return 6
    elif "oc" in id_article :
        return 7
    elif "nn" in id_article :
        return 8
    elif "dc" in id_article:
        return 9
    else :
        return 0

RE_ETAT = re.compile(r"^(\d+)(E[A-Z])$")  # sensible à la casse : évite la collision avec un multiplicatif "b", "e"...


def etats_de(n: int, articles: set) -> list:
    """États NEA, NEB... existants pour N, triés alpha sur la dernière lettre."""
    etats = [a for a in articles if (m := RE_ETAT.match(a)) and int(m.group(1)) == n]
    return sorted(etats, key=lambda a: a[-1])


def dernier_hors_etat(n, articles):
    """Dernier article de la famille n, hors états : addap2b > 2b > addap2 > 2"""
    for m in reversed(multiplicatifs):
        if f"addap{n}{m}" in articles:
            return f"addap{n}{m}"
        if f"{n}{m}" in articles:
            return f"{n}{m}"
    if f"addap{n}" in articles:
        return f"addap{n}"
    return str(n)

def dernier_de(n, articles):
    """Dernier article portant le numéro n : NEC > NEB > NEA > addap2b > 2b > addap2 > 2"""
    etats = etats_de(n, articles)
    if etats:
        return etats[-1]
    return dernier_hors_etat(n, articles)

def propager_ordre_examen(df) -> pd.DataFrame:
    """Trouve l'emplacement des articles sans amendements en reculant jusqu'au premier article précédent qui a un ordre d'examen."""
    
    id_disc = df["id_disc"].iloc[0]
    
    for index in df.index:

        if not (pd.isna(df.loc[index, "rank_bloc"]) and df.loc[index, "id_partie"] == f"{id_disc}-p1"):
            continue
        else :
            id_article = df.loc[index, "id_article"]
        
        # Trouver l'article précédent
            prev_article = find_prev_article(id_article, id_disc, df)
            ordre_max_prev_article = find_max_prev(df, id_disc, prev_article)

        if pd.isna(ordre_max_prev_article):
                # plus rien en arrière : début de la partie
                df.loc[index, "rank_bloc"] = 0
        else:
            # Attribuer le rank du dernier admt du précédent article à l'article
            df.loc[index, "rank_bloc"] = ordre_max_prev_article
    return(df)

def ordonner_art(df) :
    """Générer une colonne permettant d'ordonner les articles sans amendements"""
    df = df.copy()
    
    df["digits"] = df["article"].apply(lambda x : extract_digits(x))
    df["ordre_multiplicatif"] = df["id_article"].apply(lambda x : ordre_multiplicatif(x))
    df["ordre_av_ap"] = df["id_article"].apply(lambda x : ordre_av_ap(x))
    df = df[["id_article", "digits", "ordre_multiplicatif","ordre_av_ap"]]
    df = df.drop_duplicates()

    df = df.sort_values(["digits","ordre_multiplicatif","ordre_av_ap"])
    df["rank_in_texte"] = range(1, len(df)+1, 1)
    df.loc[df["id_article"].str.endswith("-0", na=False), "rank_in_texte"] = 0
    df.loc[df["id_article"].str.endswith("--1", na=False), "rank_in_texte"] = -1

    df = df[["id_article", "rank_in_texte"]].reset_index(drop=True)

    return(df)

def get_rank_all(df):
    """Ajoute une colonne pour ranger tous les articles dans l'ordre à l'échelle de toute la discussion"""
    df = df[["id_article","ordre_partie"]].drop_duplicates().reset_index(drop=True)
    df["rank_all"] = range(-1,len(df)-1)
    rank_all = df[["id_article", "rank_all"]]
    return(rank_all)

def find_prev_article(id_article: str, id_disc: str, df: pd.DataFrame):

    articles = set(
        article.replace(f"{id_disc}-", "")
        for article in df["id_article"].drop_duplicates().astype(str)
    )

    digit_article = extract_digits(id_article.replace(id_disc, ""))

    if digit_article is None:
        return None
    if digit_article <= 0:
        return f"{id_disc}--1"

    num_article = id_article.replace(f"{id_disc}-", "")

    if "lim" in num_article:
        prev_article = f"{id_disc}--1"

    elif "addap" in num_article:
        # addapX se place juste après X : le précédent est X lui-même
        prev_article = f"{id_disc}-{num_article.replace('addap', '')}"

    elif "addav" in num_article:
        # addavX se place juste avant X : le précédent est le dernier article de X-1
        prev_article = f"{id_disc}-{dernier_de(digit_article - 1, articles)}"

    elif (m_etat := RE_ETAT.match(num_article)):
        # NEA, NEB... : précédent = état alpha précédent, sinon le dernier de la famille hors états
        lettre = num_article[-1]
        precedents = [a for a in etats_de(digit_article, articles) if a[-1] < lettre]
        prev_num = precedents[-1] if precedents else dernier_hors_etat(digit_article, articles)
        prev_article = f"{id_disc}-{prev_num}"

    elif (multiplicatif := next(
            (m for m in sorted(multiplicatifs, key=len, reverse=True)
             if num_article.endswith(m)), None)) is not None:
        # bis, ter... : on cherche le précédent existant, en tenant compte des addap
        idx = multiplicatifs.index(multiplicatif)
        prev_num = None
        for m in reversed(multiplicatifs[:idx]):
            for candidat in (f"addap{digit_article}{m}", f"{digit_article}{m}"):
                if candidat in articles:
                    prev_num = candidat
                    break
            if prev_num:
                break
        if prev_num is None:
            prev_num = (f"addap{digit_article}"
                        if f"addap{digit_article}" in articles
                        else str(digit_article))
        prev_article = f"{id_disc}-{prev_num}"

    else:  # article principal simple
        if f"addav{digit_article}" in articles:
            prev_article = f"{id_disc}-addav{digit_article}"
        else:
            prev_article = f"{id_disc}-{dernier_de(digit_article - 1, articles)}"

    return prev_article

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