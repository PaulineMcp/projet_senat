# Import des librairies
import pandas as pd
from pathlib import Path
import sys
import math
import streamlit as st
from reportlab.platypus import KeepTogether


# Chemin de la racine
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from reportlab.lib.styles import getSampleStyleSheet
from fonctions.fonctions_scrapping_cleaning.fonctions_cleaning import abrev_article
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from io import BytesIO
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.platypus import Table, Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import pandas as pd
from fonctions.fonctions_tableau.get_tab_to_aff import retrieve_tab, retrieve_infos_disc, retrieve_info_articles





##### STYLES ####
# faut définir la fontSize en fonction du nbr de char
style_titre = ParagraphStyle(
    "Texte",
    fontName="Helvetica",
    fontSize=24,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    wordWrap="CJK",
    leading=28,
)

style_partie = ParagraphStyle(
    "Texte",
    fontName="Helvetica",
    fontSize=20,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    leading=25,
)

style_article = ParagraphStyle(
    "Texte",
    fontName="Helvetica",
    fontSize=18,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    leading=20,
)

style_vote = TableStyle([
    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#000000")),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
)


style_cellule = ParagraphStyle(
    "Cellule",
    fontName="Helvetica",
    fontSize=7,
    leading=9,  # Hauteur entre les lignes de texte
    alignment=TA_LEFT,
    wordWrap="CJK"
)

style_texte_vote = ParagraphStyle(
    "TexteVote",
    fontName="Helvetica",
    fontSize=10,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    leading=13)

style_bordure_vote = TableStyle([
    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#000000")),
    ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
])

def encadrer_vote(texte):
    paragraphe = Paragraph(texte,style_texte_vote)
    tableau = Table([[paragraphe]],hAlign="LEFT")
    tableau.setStyle(style_bordure_vote)
    return(tableau)


def df2table(df):
    # Transformer les noms de colonnes
    header = [Paragraph(str(col), style_cellule)for col in df.columns]
    data = [header]
    for ligne in df.itertuples(index=False, name=None):
        data.append([
            Paragraph(str(val) if val is not None else "", style_cellule)
            for val in ligne
        ])

    table = Table(
            data,
            colWidths= [50, 100, 90, 180, 100, 80, 80, 60, 50],
            style=[
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                #('INNERGRID', (0,0), (-1,-1), 0.25, colors.black),
                #('BOX', (0,0), (-1,-1), 1, colors.black),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C9D6")),
                #("BACKGROUND", (3, 5), (3, 5), colors.yellow))
                ],
            hAlign = 'LEFT',
            splitByRow=1,
            splitInRow=1)
    
    return table


def generer_content(df, dict_votes_articles, dict_resumes, df_infos_disc):

    content = []

    ids_articles_selectionnes = st.session_state["articles_selectionnes"]
    id_partie_selectionnee = st.session_state["partie_selectionnee"]

    if ids_articles_selectionnes :
        df = df[df["id_partie"] == id_partie_selectionnee] 
        df = df[df["id_article"].isin(ids_articles_selectionnes)]

    titre_discussion = (df_infos_disc["titre_disc_long"].iloc[0])
    content.append(Paragraph(str(titre_discussion), style_titre))
    content.append(Spacer(1, 12))

    blocs = df["id_bloc"].unique()

    titre_partie = df["titre_partie"].iloc[0]
    content.append(Paragraph(str(titre_partie), style_partie))

    for id_bloc in blocs:

        df_by_bloc = df[(df["id_bloc"] == id_bloc)]
        article = df_by_bloc["article"].iloc[0]
        id_article = df_by_bloc["id_article"].iloc[0]

        resume = str(dict_resumes.get(id_article))
        vote = str(dict_votes_articles.get(id_article))

        actual_titre_partie = df_by_bloc["titre_partie"].iloc[0]

        if actual_titre_partie != titre_partie :
            titre_partie = actual_titre_partie
            content.append(Paragraph(str(titre_partie), style_partie))
        content.append(Paragraph(str(article)))
        content.append(Paragraph(resume))

        if df_by_bloc["id_amdt"].isna().all(): 
            content.append(Paragraph(str("Pas d'amendement sur cet article")))
            if not "add" in id_article :
                content.append(Paragraph(str(f"Vote : {vote}")))
        else :
            df_by_bloc = df_by_bloc[["abrev", "amdt","nom_groupe","objet", "com", "avis_com", "avis_gouv", "sort"]]
            content.append(df2table(df_by_bloc))
            if not "add" in id_article :
                content.append(Paragraph(str(f"Vote : {vote}")))
        content.append(Spacer(1, 12))
    return(content)

    

def generer_pdf(content) : 
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer,
                            pagesize = landscape(A4),
                            leftMargin=10,
                            rightMargin=10)
    doc.build(content)
    pdf_bytes = buffer.getvalue() 
    return(pdf_bytes)


### TEST
#content = generer_content("2026-2027-SCE-155",["2026-2027-SCE-155-2", "2026-2027-SCE-155-41"])
#generer_pdf(content)