
"""
Initialiser une discussion.

Fonctions principales :
    - fetch_disc : récupérer les informations d'une discussion.
    - init_disc : enregistrer une discussion.
    - fetch_content : récupérer les parties, l'ordre et les amendements.
    - init_content : enregistrer les parties, l'ordre et les amendements.
    - fetch_articles_from_texte : récupérer les articles depuis le texte de loi.
    - fetch_articles_from_amdts : récupérer les articles depuis les amendements.
    - init_articles : enregistrer les articles.
    - fetch_avis : récupérer les avis gouvernement et commission.
    - init_avis : enregistrer les avis.
    - init_remplissage_amdts : initialiser les remplissages des amendements.
    - init_remplissage_articles : initialiser les remplissages des articles.
"""

############### IMPORTS ###############

from pathlib import Path
import sys
import re
import unicodedata
import time
import pandas as pd
import numpy as np
import math



ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fonctions.fonctions_scrapping_cleaning.fonctions_cleaning import get_id_article, get_id_bloc_article, get_id_amdt, is_ss_amdt, get_info_from_id, turn_into_ordre, normaliser_df_articles, get_bloc_article, abrev_article, turn_into_blocs, turn_into_amdts
from fonctions.fonctions_scrapping_cleaning.fonctions_scrapping import get_content_page, get_hash, get_tab_list, get_disc_info, parsing_line, get_avis_gouv, get_avis_com, get_avis
from fonctions.fonctions_bdd.upsert_bdd import upsert_df
from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_tab, retrieve_tab_autres_parties, retrieve_1_partie
from fonctions.fonctions_scrapping_cleaning.fonctions_checking import est_vide
from fonctions.fonctions_propagation import propager_ordre_examen, get_rank_all, ordonner_art

from utils import get_db

############### DISCUSSION ###############

def fetch_disc(url: str, inputs: dict) -> pd.DataFrame:
    """Récupère les informations d'une discussion."""
    infos = get_disc_info(url)

    titre_disc_long = (inputs["titre"] + " - " + infos["com_seance"] + " - " + infos["lecture"] + " - " + infos["session"])
    nb_parties = len(get_tab_list(url))
    last_hash = get_hash(url)

    disc = [{
        "id_disc": infos["id_disc"],
        "url_disc": inputs["url"],
        "titre_disc": inputs["titre"],
        "titre_disc_long": titre_disc_long,
        "nb_parties": nb_parties,
        "com_seance": infos["com_seance"],
        "lecture": infos["lecture"],
        "last_hash": last_hash,
        "lien_note": inputs["lien_note"].strip(),
        "lien_dossier": inputs["lien_dossier"].strip(),
        "url_txt": inputs["url_txt"],
        "is_active": 1
    }]

    df = pd.DataFrame(disc)
    print("Infos de la discussion récupérées")

    return(df)

def init_disc(url: str, inputs: dict, conn=None) -> None:
    """Récupère et enregistre les informations d'une discussion."""
    df = fetch_disc(url, inputs)
    if conn is None:
        with get_db() as conn:
            upsert_df("discussion", df, "id_disc", conn=conn)
    else:
        upsert_df("discussion", df, "id_disc", conn=conn)
    print("Discussion créée")
    return(None)

############### PARTIES ET AMENDEMENTS ###############
def fetch_content(id_disc: str, conn=None):
    """ Récupère le contenu d'une discussion. Renvoie : df_parties, df_ordre, df_content"""

    url_disc = get_info_from_id(id_disc,"url_disc",conn=conn)
    nb_parties = get_info_from_id(id_disc, "nb_parties", conn=conn)
    soup = get_content_page(url_disc)

    df_parties = []
    df_raw = pd.DataFrame(columns=["article","lien_article","amdt","lien_amdt","auteur","url_senateur","sort"])
    df_ordre = pd.DataFrame(columns=["id_amdt","ordre_examen"])
    df_amdts = pd.DataFrame(columns=["id_amdt","id_bloc","amdt", "is_ss_amdt", "lien_amdt", "auteur", "url_senateur", "sort", "is_active"])
    df_blocs = pd.DataFrame(columns=["id_bloc", "id_partie","id_article","article","is_artificiel","occur","rank_bloc","is_last","is_active","page"])

    ############### DISCUSSION AVEC UNE SEULE PARTIE ###############

    if nb_parties == 1 :

        # Création de df_partie 
        df_parties.append({
            "id_partie": id_disc + "-p1",
            "id_disc": id_disc,
            "titre_partie": "Première et unique partie",
            "ordre_partie": 1,
            "is_active" : 1 })

        tbody = soup.find("tbody")

        # Création de df_ordre et df_content
        if tbody is not None:
            lines = tbody.find_all("tr")
            parsed = [parsing_line(line) for line in lines]
            df = pd.DataFrame(parsed)
            

            if not df.empty:
                df_ordre = turn_into_ordre(df, id_disc, 1)
                df_amdts = turn_into_amdts(df, id_disc, 1, conn=conn)
                df_raw = df
                
    ############### DISCUSSION AVEC PLUSIEURS PARTIES ###############

    else:
        tables = soup.find_all("table")
        ordre = 1

        for table in tables:
            titre = table.find_previous("h5")

            if titre is None:
                titre = "Première partie"
            else:
                titre = titre.get_text(strip=True)

            # Création de df_partie
            df_parties.append({
                "id_partie": id_disc + "-p" + str(ordre),
                "id_disc": id_disc,
                "titre_partie": titre.capitalize(),
                "ordre_partie": ordre,
                "is_active" : 1
            })

            tbody = table.find("tbody")

            # Création de df_ordre et df_content
            if tbody is not None:
                lines = tbody.find_all("tr")
                parsed = [parsing_line(line) for line in lines]
                df_tmp = pd.DataFrame(parsed)

                if not df_tmp.empty:
                    df_ordre_tmp = turn_into_ordre(df_tmp, id_disc, ordre)
                    df_amdts_tmp = turn_into_amdts(df_tmp, id_disc, ordre, conn=conn)
                    df_amdts_tmp["id_partie"] = id_disc + "-p" + str(ordre)

                    df_raw = pd.concat([df_raw, df_tmp], ignore_index = True)
                    df_ordre = pd.concat([df_ordre, df_ordre_tmp],ignore_index=True)
                    df_amdts = pd.concat([df_amdts, df_amdts_tmp],ignore_index=True)

            ordre += 1
    

    ############### FINALISATION ###############
    df_parties = pd.DataFrame(df_parties)
    df_blocs, df_amdts = turn_into_blocs(df_amdts, id_disc, 1, conn=conn)
    return(df_parties, df_blocs, df_ordre, df_amdts, df_raw)

def init_parties(content, conn = None) -> None:
    df_parties, df_bloc, df_ordre, df_content,df_raw = content

    if conn is None:
        with get_db() as conn:
            init_parties(content, conn=conn)    # initialise la conn et relance la fonction
        return
    
    if not df_parties.empty:
        upsert_df("parties", df_parties, "id_partie", conn=conn)
    print("Parties crées en BDD")
    return(None)

def init_blocs(content, conn = None) -> None :
    df_parties, df_bloc, df_ordre, df_content,df_raw = content
    if conn is None:
        with get_db() as conn:
            init_blocs(content, conn=conn)    # initialise la conn et relance la fonction
        return

    if not df_bloc.empty :
        upsert_df("blocs", df_bloc, "id_bloc", conn=conn)
    print("Blocs crées en BDD")
    return(None)

def init_ordre(content, conn = None) -> None :
    df_parties, df_bloc, df_ordre, df_content,df_raw = content
    if conn is None:
        with get_db() as conn:
            init_ordre(content, conn=conn)    # initialise la conn et relance la fonction
        return
    if not df_ordre.empty:
        upsert_df("ordre_examen", df_ordre, "id_amdt", conn=conn)
    print("Ordre créés en BDD")
    return(None)

def init_amdts(content, conn = None) -> None :
    df_parties, df_bloc, df_ordre, df_content,df_raw = content
    if conn is None:
        with get_db() as conn:
            init_amdts(content, conn=conn)    # initialise la conn et relance la fonction
        return
    if not df_content.empty:
        df_content["is_active"] = 1
        upsert_df("amdts", df_content, "id_amdt", conn=conn)
    print("Amdts créés en BDD")
    return(None)

############### ARTICLES ###############
def fetch_articles_from_texte(id_disc: str, conn=None ) -> pd.DataFrame:
    """ Récupère les articles identifiés dans le texte de loi"""
    url_articles = get_info_from_id( id_disc, "url_txt", conn=conn)

    if not url_articles:
        return pd.DataFrame()

    soup = get_content_page(url_articles)
    articles = soup.find_all("p", {"class": "TCNumArticle"})

    df = []
    for article in articles:
        try:
            lien_article = (url_articles + "#"+ article.find("a")["id"])

        except (TypeError, KeyError):
            lien_article = "Pas de lien vers l'article"

        article_texte = re.sub(r"\([^()]*\)","", article.get_text(strip=True)).strip() # retirer le texte entre ()
        id_article = (id_disc + "-" + get_id_article(article_texte))

        df.append({
            "id_article": id_article,
            "article": article_texte,
            "lien_article": lien_article
        })
    df = pd.DataFrame(df).drop_duplicates()
    return(df)

def fetch_articles_from_amdts(content, id_disc, conn = None) -> pd.DataFrame:
    df_parties, df_blocs, df_ordre, df_amdts, df_raw = content
    df = df_raw[["article", "lien_article"]]
    df = df.drop_duplicates()
    df["id_article"] = (id_disc + "-" + df["article"].apply(get_id_article))
    df = df[["id_article", "article", "lien_article"]]
    if df.empty:
        df = pd.DataFrame(columns=["id_article", "article", "lien_article"])
    return(df)

def init_articles(id_disc: str, content, conn=None) -> None:
    """Récupère et enregistre les articles"""

    if conn is None:
        with get_db() as conn:
            init_articles(id_disc, content, conn=conn)
        return

    # Récupère les articles des deux sources
    df_art_from_amdts = fetch_articles_from_amdts(content, id_disc)
    df_art_from_txt = fetch_articles_from_texte(id_disc, conn=conn)
    df = pd.concat([df_art_from_amdts, df_art_from_txt], ignore_index=True)
    df["is_active"] = 1

    # Ordonne les articles dans l'ordre
    ## Index
    rank_art = ordonner_art(df)
    ## Merge de l'index
    df = df.merge(rank_art, on="id_article", how="left")

    df["id_disc"] = id_disc
    df = normaliser_df_articles(df)
    df["abrev"] = df["article"].apply(lambda x : abrev_article(x))
    df = df[["id_disc","id_article", "rank_in_texte","article","lien_article","abrev","is_active"]]

    if not df.empty:
        upsert_df("articles", df, "id_article", conn=conn)

    print(f"{len(df)} articles récupérés.")

############### AVIS ###############
def fetch_avis(id_disc: str, conn=None, pause: float = 0.5) -> pd.DataFrame:
    """Récupère les avis des amendements nouveaux ou sans avis. Un avis déjà renseigné n'est jamais écrasé. Renvoie (id_amdt, avis_gouv, avis_com)."""
    requete = """
        SELECT amdts.id_amdt, amdts.lien_amdt, avis.avis_gouv, avis.avis_com
        FROM amdts
        JOIN blocs ON amdts.id_bloc = blocs.id_bloc
        JOIN parties ON parties.id_partie = blocs.id_partie
        LEFT JOIN avis ON avis.id_amdt = amdts.id_amdt
        WHERE parties.id_disc = ?
          AND amdts.is_active = 1
          AND (avis.id_amdt IS NULL
               OR avis.avis_gouv IS NULL OR avis.avis_gouv IN (?, ?, ?)
               OR avis.avis_com  IS NULL OR avis.avis_com  IN (?, ?, ?))
    """
    params = (id_disc, *("En cours de récupération", "Pas d'avis", "NA"), *("En cours de récupération", "Pas d'avis", "NA"))

    if conn is None:
        with get_db() as c:
            df = pd.read_sql(requete, c, params=params)
            com_seance = get_info_from_id(id_disc,"com_seance", conn=conn if conn is not None else c)
    else:
        df = pd.read_sql(requete, conn, params=params)
        com_seance = get_info_from_id(id_disc, "com_seance", conn=conn if conn is not None else c)

    resultats = []
    for id_amdt, lien, avis_gouv_actuel, avis_com_actuel in df.itertuples(index=False, name=None):
        print(f"Récupération des avis de :{id_amdt}")
        if com_seance == "Commission":
            gouv, com = "Pas d'avis car com", "Pas d'avis car com"

        else:
            gouv, com = get_avis(lien)                 # page chargée une seule fois
            time.sleep(pause)
            if gouv is None or com is None:            # échec réseau : on retentera au prochain passage
                continue

        # On ne remplace que ce qui est vide : un avis déjà trouvé est conservé
        gouv_final = gouv if est_vide(avis_gouv_actuel) else avis_gouv_actuel
        com_final = com if est_vide(avis_com_actuel) else avis_com_actuel
        resultats.append((id_amdt, gouv_final, com_final))

    print(f"Avis traités : {len(resultats)} sur {len(df)} candidats")
    return pd.DataFrame(resultats, columns=["id_amdt", "avis_gouv", "avis_com"])

def init_avis(id_disc: str, conn=None) -> None:
    """Récupère et enregistre les avis."""
    if conn is None:
        with get_db() as conn:
            init_avis(id_disc, conn=conn)
        return

    df = fetch_avis(id_disc, conn=conn)
    if not df.empty:
        upsert_df("avis", df, "id_amdt", conn=conn)

############### REMPLISSAGE AP DES AMENDEMENTS ###############
def init_remplissage_amdts(id_disc: str, conn=None) -> None:
    """ Initialise les objets, commentaires et propositions de vote uniquement pour les amendements non encore initialisés."""
    if conn is None:
        with get_db() as conn:
            init_remplissage_amdts(id_disc, conn=conn)
        return

    df = pd.read_sql("""
        SELECT DISTINCT amdts.id_amdt
        FROM amdts
        JOIN blocs ON blocs.id_bloc = amdts.id_bloc
        JOIN parties ON parties.id_partie = blocs.id_partie
        WHERE parties.id_disc = ?
        AND NOT EXISTS
            (SELECT 1
            FROM remplissage_ap_amdt
            WHERE remplissage_ap_amdt.id_amdt = amdts.id_amdt)""",
        conn, params=(id_disc,))

    if df.empty:
        print("Aucun nouvel amendement à initialiser.")
        return

    df["objet"] = "À compléter"
    df["proposition_vote_amdt"] = "À définir"
    df["com"] = ""
    df["proposition_vote_amdt"] = "À définir"

    upsert_df(
        "remplissage_ap_amdt",
        df,
        "id_amdt",
        conn=conn
    )

    print(f"{len(df)} amendements initialisés.")
    return None

############### REMPLISSAGE AP DES ARTICLES ###############
def init_remplissage_articles(id_disc: str, conn=None) -> None:
    """Initialise les résumés et propositions de vote uniquement pour les articles non encore initialisés"""
    if conn is None:
        with get_db() as conn:
            init_remplissage_articles(id_disc, conn=conn)
        return

    df = pd.read_sql("""
        SELECT DISTINCT articles.id_article
        FROM articles
        WHERE articles.id_disc = ?
        AND NOT EXISTS (
            SELECT 1
            FROM remplissage_ap_article
            WHERE remplissage_ap_article.id_article = articles.id_article)""",
            conn, params=(id_disc,))

    if df.empty:
        print("Aucun nouvel article à initialiser.")
        return

    df["resume_article"] = None
    df["proposition_vote_article"] = None

    upsert_df("remplissage_ap_article", df, "id_article", conn=conn)
    print(f"{len(df)} articles initialisés.")
    return None

#################################################################

def define_rank_blocs(id_disc,conn = None) :
    # Récupère les articles sans amdts
    if conn is None:
        with get_db() as conn:
            return define_rank_blocs(id_disc, conn=conn)

    # Récupère les blocs
    df_blocs = pd.read_sql("""
        SELECT 
        parties.id_disc,
        blocs.id_bloc,
        blocs.id_partie,
        blocs.id_article,
        blocs.is_artificiel,
        blocs.occur,
        blocs.rank_bloc,
        blocs.is_last,
        blocs.is_active,
        articles.rank_in_texte
        FROM blocs
        LEFT JOIN parties
        ON parties.id_partie = blocs.id_partie
        LEFT JOIN articles
        ON articles.id_article = blocs.id_article
        WHERE parties.id_disc = ? AND blocs.is_active = 1""",
        conn, params=(id_disc,))

    # Récupère les articles sans amendements de la p1
    df_articles_ss_amdt_p1 = pd.read_sql("""
                    SELECT articles.id_disc,
                            articles.id_article,
                            articles.rank_in_texte,
                            articles.article,
                            articles.lien_article,
                            articles.abrev 
                    FROM articles
                    WHERE articles.id_disc = ? AND articles.is_active = 1
                    AND NOT EXISTS (
                        SELECT 1
                        FROM blocs
                        JOIN amdts ON amdts.id_bloc = blocs.id_bloc
                        WHERE blocs.id_article = articles.id_article
                        AND blocs.id_partie = ? AND blocs.is_active = 1 AND amdts.is_active = 1)"""
        , conn, params = (id_disc, f"{id_disc}-p1"))
  
    # Initialise les cols
    df_articles_ss_amdt_p1["id_article_tmp"] = df_articles_ss_amdt_p1["article"].apply(lambda x : get_id_article(x))
    df_articles_ss_amdt_p1["id_bloc"] = id_disc + "-p1-" + df_articles_ss_amdt_p1["id_article_tmp"] + "-o0"
    df_articles_ss_amdt_p1["id_partie"] = f"{id_disc}-p1"
    df_articles_ss_amdt_p1["is_artificiel"] = 1
    df_articles_ss_amdt_p1["occur"] = 0
    df_articles_ss_amdt_p1["is_active"] = 1
    df_articles_ss_amdt_p1["is_last"] = None # sera calculé plus tard
    df_articles_ss_amdt_p1["rank_bloc"] = None # idem
    df_articles_ss_amdt_p1 = df_articles_ss_amdt_p1[["id_disc", "id_bloc", "id_partie", "id_article", "is_artificiel", "occur", "rank_bloc", "is_last", "is_active","rank_in_texte"]]

    df_blocs_total = pd.concat([df_blocs,df_articles_ss_amdt_p1], ignore_index=True)
    
    df_blocs_total_complete = propager_ordre_examen(df_blocs_total)
    df_blocs_total_complete = df_blocs_total_complete.sort_values(["rank_bloc","rank_in_texte"])
    
    # On réécrit rank_bloc
    df_blocs_total_complete["rank_bloc"] = range(1,len(df_blocs_total_complete)+1, 1)
    # On calcule les pages
    df_blocs_total_complete["is_last"] = (~df_blocs_total_complete["id_article"].duplicated(keep="last")).astype(int)
    df_blocs_total_complete["page"] = df_blocs_total_complete["rank_bloc"].apply(lambda x : (math.floor(x/5)) + 1 if x > 0 else 1)

    df_blocs = df_blocs_total_complete[["id_bloc","id_partie","id_article","is_artificiel","occur","rank_bloc","is_last", "is_active", "page"]]
    return(df_blocs)

def complete_blocs(df_updated_ranks, conn = None):
    if conn is None:
        with get_db() as conn:
            complete_blocs(df_updated_ranks, conn=conn)    # initialise la conn et relance la fonction
        return

    if not df_updated_ranks.empty :
        upsert_df("blocs", df_updated_ranks, "id_bloc", conn=conn)
    print("Blocs updatés en BDD")
    return(None)

# TEST
#fetch_avis("2024-2025-SCE-62")
#init_remplissage_amdts("2024-2025-SCE-62")
#init_remplissage_articles("2024-2025-SCE-62")