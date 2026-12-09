from utils import *

def change_active_disc(id_disc, n):
    with get_db() as conn :
        #st.write(f"PARAM 1 : {id_disc}, type : {type(id_disc)}")
        #st.write(f"PARAM 2 : {n}, type : {type(n)}")
        #st.write(f"REQUETE : UPDATE discussion SET is_archived = {n} WHERE id_disc = '{id_disc}'")
        conn.execute(f"UPDATE discussion SET is_archived = ? WHERE id_disc = ?",(n, id_disc),)
        conn.commit()
    