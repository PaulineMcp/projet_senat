import pandas as pd
from pathlib import Path
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils import get_db


def upsert_df(table, df, cle_pk, conn=None) -> None:
    """Insère les nouvelles lignes et met à jour les existantes."""
    if df.empty:
        return

    cols = list(df.columns)
    maj = ", ".join(f"{c} = excluded.{c}" for c in cols if c != cle_pk)
    
    request = f"""INSERT INTO {table} ({', '.join(cols)})
                    VALUES ({', '.join('?' * len(cols))})
                    ON CONFLICT({cle_pk}) DO UPDATE SET {maj}"""
    
    if conn is None:
        with get_db() as conn:
            conn.executemany(request, df.itertuples(index=False, name=None))      
    else:
        conn.executemany(request, df.itertuples(index=False, name=None))
    print("Envoi des données en BDD")


def del_tab(id_disc, conn = None) :
    """Supprime une discussion"""
    if not id_disc:
            return
    else : 
        request = f"DELETE FROM discussion WHERE id_disc = '{id_disc}'"
        if conn is None:
            with get_db() as conn:
                print("nouvelle con")
                print(request)
                conn.execute(request)        
        else:
            print(request)
            conn.execute(request)
        st.switch_page("pages/liste_discussions.py")

def modif_titre_disc(id_disc, new_titre, conn = None):
    if not id_disc:
            return
    else : 
        request = f"UPDATE discussion SET titre_disc ='{new_titre}', titre_disc_long = '{new_titre}' WHERE id_disc = '{id_disc}'"
        print(request)
        if conn is None:
            with get_db() as conn:
                print("nouvelle con")
                print(request)
                conn.execute(request)        
        else:
            print(request)
            conn.execute(request)