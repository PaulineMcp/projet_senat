def sauvegarder_modifications() -> bool:
    """
    Sauvegarde les modifications en attente dans la base.

    Les trois sources de modifications sont directement récupérées
    depuis st.session_state :
        - pending_amdt
        - pending_votes
        - pending_resumes
    """

    pending_amdt = st.session_state.get("pending_amdt",{})
    pending_votes = st.session_state.get("pending_votes",{})
    pending_resumes = st.session_state.get("pending_resumes",{})

    conn = None

    try:

        with get_db() as conn:

            conn.execute(
                "PRAGMA busy_timeout = 5000"
            )

            # --------------------------------------------------
            # 1. SAUVEGARDE DES AMENDEMENTS
            # --------------------------------------------------

            colonnes_autorisees = {
                "objet",
                "com",
                "proposition_vote_amdt"
            }

            for id_amdt, modifications in pending_amdt.items():

                modifications_valides = {
                    colonne: valeur
                    for colonne, valeur in modifications.items()
                    if colonne in colonnes_autorisees
                }

                if not modifications_valides:
                    continue

                colonnes = list(
                    modifications_valides.keys()
                )

                set_sql = ", ".join(
                    f"{colonne} = ?"
                    for colonne in colonnes
                )

                valeurs = []

                for colonne in colonnes:

                    valeur = modifications_valides[colonne]

                    if pd.isna(valeur):
                        valeur = None

                    valeurs.append(valeur)

                cursor = conn.execute(
                    f"""
                    UPDATE remplissage_ap_amdt
                    SET {set_sql}
                    WHERE id_amdt = ?
                    """,
                    (*valeurs, id_amdt)
                )

                if cursor.rowcount == 0:
                    raise ValueError(
                        f"L'amendement {id_amdt} "
                        "n'existe plus dans la base de données."
                    )

            # --------------------------------------------------
            # 2. SAUVEGARDE DES VOTES
            # --------------------------------------------------

            for id_article, vote in pending_votes.items():

                ancien_vote_db = st.session_state.get(
                    f"dernier_vote_db_{id_article}"
                )

                if valeurs_identiques(
                    vote,
                    ancien_vote_db
                ):
                    continue

                conn.execute(
                    """
                    INSERT INTO remplissage_ap_article (
                        id_article,
                        proposition_vote_article
                    )
                    VALUES (?, ?)

                    ON CONFLICT(id_article) DO UPDATE SET
                        proposition_vote_article =
                        excluded.proposition_vote_article
                    """,
                    (
                        id_article,
                        vide(vote)
                    )
                )

            # --------------------------------------------------
            # 3. SAUVEGARDE DES RESUMES
            # --------------------------------------------------

            for id_article, resume in pending_resumes.items():

                ancien_resume_db = st.session_state.get(
                    f"dernier_resume_db_{id_article}"
                )

                if valeurs_identiques(
                    resume,
                    ancien_resume_db
                ):
                    continue

                resume_a_sauvegarder = (
                    vide(resume) or None
                )

                conn.execute(
                    """
                    INSERT INTO remplissage_ap_article (
                        id_article,
                        resume_article
                    )
                    VALUES (?, ?)

                    ON CONFLICT(id_article) DO UPDATE SET
                        resume_article = excluded.resume_article
                    """,
                    (
                        id_article,
                        resume_a_sauvegarder
                    )
                )

            conn.commit()

        # ------------------------------------------------------
        # 4. NETTOYAGE APRES SAUVEGARDE REUSSIE
        # ------------------------------------------------------

        st.session_state["pending_amdt"] = {}
        st.session_state["pending_votes"] = {}
        st.session_state["pending_resumes"] = {}

        # Mise à jour des valeurs de référence en session.
        for id_article, vote in pending_votes.items():
            st.session_state[
                f"dernier_vote_db_{id_article}"
            ] = vide(vote)

        for id_article, resume in pending_resumes.items():
            st.session_state[
                f"dernier_resume_db_{id_article}"
            ] = vide(resume) or None

        return True

    except Exception as e:

        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass

        st.error(
            f"Erreur d'enregistrement : {e}"
        )

        return False
