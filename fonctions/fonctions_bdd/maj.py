############### IMPORTS ###############

import pandas as pd
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

print(ROOT)

from utils import *
from fonctions.fonctions_scrapping_cleaning.fonctions_scrapping import get_hash
from fonctions.fonctions_bdd.upsert_bdd import upsert_df
from fonctions.fonctions_propagation import ordonner_art

from fonctions.fonctions_bdd.init_discussion import fetch_content, fetch_articles_from_texte, fetch_articles_from_amdts, fetch_disc, define_rank_blocs, complete_blocs
from fonctions.fonctions_scrapping_cleaning.fonctions_cleaning import normaliser_df_articles, abrev_article

# Récupération des discussions actives
with get_db() as conn:

    df_active_disc = pd.read_sql("""
        SELECT
            id_disc,
            last_hash,
            url_disc,
            titre_disc,
            lien_note,
            lien_dossier,
            url_txt,
            com_seance
        FROM discussion
        WHERE is_active = 1""",
        conn)

    # Mise à jour des discussions 
    for (id_disc, last_hash, url_disc, titre, lien_note, lien_dossier, url_txt, com_seance) in df_active_disc.itertuples(index=False, name=None):
        print(f"\n########## Discussion : {id_disc} ##########")

        try:
        ############### VÉRIFICATION DU HASH ###############
            actual_hash = get_hash(url_disc)
            #if actual_hash == last_hash:
            #    print("Discussion à jour")
            #    continue
            #print("# Actualisation de la discussion")

            inputs = {
                "titre": titre,
                "url": url_disc,
                "lien_note": lien_note,
                "lien_dossier": lien_dossier,
                "url_txt": url_txt}
            updated_disc = fetch_disc(url_disc, inputs)

            content = fetch_content(id_disc, conn)
            updated_parties, updated_blocs, updated_ordre, updated_amdts, updated_raw = content
            print("# Contenu récupéré")

            # Actualisation des articles
            previous_nb_article = conn.execute(f"SELECT COUNT(id_article) FROM articles WHERE id_disc = '{id_disc}'").fetchone()[0]

            updated_art_from_txt = fetch_articles_from_texte(id_disc, conn)
            print("# Articles from texte récupérés")

            updated_art_from_amdts = fetch_articles_from_amdts(content, id_disc, conn)
            print("# Articles from amdts récupérés")

            updated_art = pd.concat([updated_art_from_amdts, updated_art_from_txt],ignore_index=True)

            rank_art = ordonner_art(updated_art)
            updated_art = updated_art.merge(rank_art, on="id_article", how="left")
            updated_art["id_disc"] = id_disc
            updated_art["is_active"] = 1
            updated_art = normaliser_df_articles(updated_art)
            updated_art["abrev"] = updated_art["article"].apply(lambda x : abrev_article(x))
            updated_art = updated_art[["id_disc","id_article", "rank_in_texte","article","lien_article","abrev", "is_active"]]

            # A AFFINER
            pd1 = set(updated_art["id_article"])
            pd2 = set(pd.read_sql(f"SELECT id_article FROM articles WHERE id_disc = '{id_disc}'", conn)["id_article"])
            diff = pd2.difference(pd1)
            calcul = "ajouté(s)" if len(diff) > 0 else "retiré(s)"
            print(calcul)
            #if diff != 0 :
            #    chgmt_articles = [chgmt_articles.append(item)for item in diff]
            upsert_df("articles", updated_art, "id_article", conn = conn)
            #print(f"Articles actualisés : ({len(updated_art) - previous_nb_article}) article(s) {calcul} : {chgmt_articles} ")

            # Actualisation des parties
            # Désactive toutes les parties
            conn.execute("""
                UPDATE parties
                SET is_active = 0
                WHERE parties.id_disc = ?""",
                (id_disc,))
            if not updated_parties.empty:
                upsert_df("parties",updated_parties,"id_partie", conn=conn)
                print("# Parties actualisées")

            # Actualisation des blocs
            # Désactive tous les blocs de la discussion
            conn.execute("""
                UPDATE blocs
                SET is_active = 0, page = 0, rank_bloc = 0
                WHERE id_bloc IN (
                    SELECT id_bloc
                    FROM blocs
                    LEFT JOIN parties
                    ON parties.id_partie = blocs.id_partie
                    WHERE parties.id_disc = ?)""",
                (id_disc,))
            if not updated_blocs.empty :
                updated_blocs.to_csv("updated_blocs_sent_bdd.csv") # ça => semble bon
                upsert_df("blocs", updated_blocs, "id_bloc", conn=conn)
                print("# Blocs actualisés")
            
            # Actualisation des amdts  
            ## Désactive tous les amdts de la discussion
            conn.execute("""
                UPDATE amdts
                SET is_active = 0
                WHERE id_bloc IN (
                    SELECT id_bloc
                    FROM blocs
                    LEFT JOIN parties
                    ON parties.id_partie = blocs.id_partie
                    WHERE parties.id_disc = ?)""",
                (id_disc,))
            
            if not updated_amdts.empty:
                updated_amdts["is_active"] = 1  # Réactiver les amendements toujours présents
                upsert_df("amdts", updated_amdts, "id_amdt", conn=conn)
                # afficher aussi les nouveaux et combien
                print(f"{len(updated_amdts)} amendements récupérés.")
        
            if not updated_ordre.empty:
                upsert_df("ordre_examen", updated_ordre, "id_amdt", conn=conn)
                print("# Ordre actualisé")

            # Rédéfinit les ranks et des pages
            df = define_rank_blocs(id_disc,conn)
            complete_blocs(df, conn) # juste l'envoi en bdd

            # Actualisation des avis : créer une ligne "en cours" pour les avis qui seront remplis par le script maj_avis.py
            # En commission, il n'y a rien à récupérer : pas besoin d'attendre le script d'avis
            defaut_avis = "Pas d'avis" if com_seance == "Commission" else "En cours de récupération"
            df_new_avis = pd.read_sql("""
                SELECT DISTINCT amdts.id_amdt
                FROM amdts
                LEFT JOIN blocs ON blocs.id_bloc = amdts.id_bloc
                LEFT JOIN parties ON parties.id_partie = blocs.id_partie
                WHERE parties.id_disc = ?
                AND amdts.is_active = 1
                AND NOT EXISTS (SELECT 1 FROM avis WHERE avis.id_amdt = amdts.id_amdt) """,
                conn, params=(id_disc,))

            if not df_new_avis.empty:
                df_new_avis["avis_gouv"] = defaut_avis
                df_new_avis["avis_com"] = defaut_avis
#                upsert_df("avis", df_new_avis, "id_amdt", conn=conn)
                print(f"{len(df_new_avis)} avis initialisés")

            # Initialisation de nouveaux remplissage sur amdts
            df_new_amdts = pd.read_sql("""
                SELECT DISTINCT amdts.id_amdt
                FROM amdts
                JOIN blocs ON blocs.id_bloc = amdts.id_bloc
                JOIN parties ON parties.id_partie = blocs.id_partie
                WHERE parties.id_disc = ?
                AND NOT EXISTS (SELECT 1 FROM remplissage_ap_amdt WHERE remplissage_ap_amdt.id_amdt = amdts.id_amdt)""",
                conn, params=(id_disc,))

            if not df_new_amdts.empty:
                df_new_amdts["objet"] = "À compléter"
                df_new_amdts["com"] = ""
                df_new_amdts["proposition_vote_amdt"] = "À définir"

#                upsert_df("remplissage_ap_amdt",df_new_amdts,"id_amdt", conn=conn)
                print(f"{len(df_new_amdts)} nouveaux amendements initialisés.")
            else:
                print("Aucun nouveau remplissage_amendement à initialiser")

            df_new_articles = pd.read_sql("""
                SELECT DISTINCT articles.id_article
                FROM articles
                WHERE articles.id_disc = ?
                AND NOT EXISTS (SELECT 1 FROM remplissage_ap_article WHERE remplissage_ap_article.id_article = articles.id_article)""",
                conn, params=(id_disc,))

            if not df_new_articles.empty:
                df_new_articles["resume_article"] = None
                df_new_articles["proposition_vote_article"] = None
#                upsert_df("remplissage_ap_article", df_new_articles, "id_article", conn=conn)
                print(f"{len(df_new_articles)} nouveaux articles initialisés.")
            else:
                print("Aucun nouveau remplissage_article à initialiser.")

            # Cette opération intervient en dernier ainsi le hash n'est actualisé que si tout le reste a réussi.
#            upsert_df("discussion", updated_disc, "id_disc", conn=conn)
            print(f"Discussion {id_disc} actualisée avec succès.")

        except Exception as e:

            print(f"ERREUR lors de la mise à jour de {id_disc} : {e}")
            traceback.print_exc()
            print("Les modifications de cette discussion ont été annulées si l'erreur est survenue pendant la transaction.")

print("\n########## FIN DES MISES À JOUR ##########")

