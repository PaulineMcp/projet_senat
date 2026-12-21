# Import des librairies
import pandas as pd
from pathlib import Path
import sys
import math
import streamlit as st
from reportlab.platypus import KeepTogether
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4

# Chemin de la racine
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("DejaVu", str(ROOT / "dejavu-sans-all-fonts/dejavusans/DejaVuSans.ttf")))

#dejavusans = TTFont('dejavu-sans-all-fonts/dejavusans/DejaVuSans.ttf')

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
    fontName="DejaVu",
    fontSize=24,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    wordWrap="CJK",
    leading=28,
)

style_partie = ParagraphStyle(
    "Texte",
    fontName="DejaVu",
    fontSize=20,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    leading=25,
    spaceAfter = 10,
)

style_article = ParagraphStyle(
    "Texte",
    fontName="DejaVu",
    fontSize=14,
    textColor=colors.HexColor("#333333"),
    alignment=TA_LEFT,
    leading=20,
)

style_vote = ParagraphStyle(   
    "Texte",
    fontName= "DejaVu",
    fontSize=10,
    textColor=colors.HexColor("#000000"),
    alignment=TA_LEFT,
    spaceBefore = 8,
    leading=20,)

style_cellule = ParagraphStyle(
    "Cellule",
    fontName="DejaVu",
    fontSize=7,
    leading=9,  # Hauteur entre les lignes de texte
    alignment=TA_LEFT,
    wordWrap="CJK"
)



COULEURS_SORT = {
    "Adopté": colors.HexColor("#198754"),
    "Rejeté": colors.HexColor("#dc0425"),
    "Retiré": colors.HexColor("#1b1e3b"), 
    "Tombé": colors.HexColor("#1b1e3b"),
    "Non soutenu": colors.HexColor("#1b1e3b"), 
}
COULEURS_PARTI = {
    "(GEST)": colors.HexColor("#079C63"),
    "Gouvernement": colors.HexColor("#A09CD6"),
}

OPTIONS = [
    "🟢 Pour",
    "🟡 Plutôt pour",
    "🟠 Plutôt contre",
    "🔴 Contre",
    "⚪️ Abstention",
    "🔵 Selon débat"
]

COULEURS = {
    "Plutôt pour": "yellow",
    "Plutôt contre": "orange",
    "Contre": "red",
    "Pour": "green",
    "Abstention": "white",
    "Selon débat": "blue",
}

def vote_cleaner(vote):
    if vote == "Pas de vote défini":
        return vote
    if vote == "À définir" :
        return vote
    for label, color in COULEURS.items():
        if label in vote:
            return f'<img src="images/{color}_circle.png" width="9" height="9" valign="-1"/>{vote[1:]}'

    return "Pas de vote identifié"

def df2table(df):
    header = [Paragraph(str(col), style_cellule) for col in df.columns]
    data = [header]

    styles = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C9D6")),
    ]

    idx_sort = list(df.columns).index("Sort")
    idx_parti = list(df.columns).index("Auteur·ice")
    idx_prop_vote = list(df.columns).index("Proposition de vote")

    for i, ligne in enumerate(df.itertuples(index=False, name=None), start=1):
        ligne = list(ligne)  # tuple -> liste, pour pouvoir modifier

        # Cellules "normales" : texte échappé (évite que &, < ou > cassent le Paragraph)
        cellules = ["" if pd.isna(val) else escape(str(val))for val in ligne]

        # Cellule de vote : on y met le balisage <font ...> (donc pas échappé)
        if not pd.isna(ligne[idx_prop_vote]) and str(ligne[idx_prop_vote]).strip():
            cellules[idx_prop_vote] = vote_cleaner(str(ligne[idx_prop_vote]))

        data.append([Paragraph(texte, style_cellule) for texte in cellules])

        valeur_prop_vote = str(ligne[idx_sort]).strip()

        valeur_sort = str(ligne[idx_sort]).strip()
        if valeur_sort in COULEURS_SORT:
            styles.append(("BACKGROUND", (idx_sort, i), (idx_sort, i), COULEURS_SORT[valeur_sort]))

        valeur_parti = str(ligne[idx_parti]).strip().lower()
        for cle, couleur in COULEURS_PARTI.items():
            if cle.lower() in valeur_parti:
                styles.append(("BACKGROUND", (idx_parti, i), (idx_parti, i), couleur))

    table = Table(
            data,
            colWidths= [50, 80, 70, 180, 100, 81.21, 80, 100, 50, 60],
            style= styles,
            hAlign = 'LEFT',
            splitByRow=1,
            splitInRow=1,)

   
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


        if pd.isna(dict_resumes.get(id_article)) or str(dict_resumes.get(id_article)).strip() == "":
            resume = "Pas de résumé défini"
        else:
            resume = str(dict_resumes.get(id_article))

        if pd.isna(dict_votes_articles.get(id_article)) or str(dict_votes_articles.get(id_article)).strip() == "":
            vote = "Pas de vote défini"
        else:
            vote = str(dict_votes_articles.get(id_article))

        actual_titre_partie = df_by_bloc["titre_partie"].iloc[0]

        if actual_titre_partie != titre_partie :
            titre_partie = actual_titre_partie
            content.append(Paragraph(str(titre_partie), style_partie))
            content.append(Spacer(100, 100)) # not working

        #content.append(Paragraph(str(article)))
        #content.append(Paragraph(resume))
        article_resume = [[Paragraph(str(f"{article} :"), style_article),Paragraph(resume)]]
        width_article = stringWidth(f"{article} :", "DejaVu", 14) + 10
        width_resume = 700 - width_article
        inline_article_resume = Table(article_resume, colWidths=[width_article,width_resume], hAlign="LEFT")
        inline_article_resume.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#FF0000")),]))
        content.append(inline_article_resume)

        if df_by_bloc["id_amdt"].isna().all(): 
            content.append(Paragraph(str("Pas d'amendement sur cet article")))
            if not "add" in id_article :
                content.append(Paragraph(str(f"Vote : {vote_cleaner(vote)}"), style_vote))
        else :
            df_by_bloc = df_by_bloc[["abrev", "amdt","nom_groupe","objet", "com", "avis_com", "avis_gouv", "proposition_vote_amdt","sort"]]
            df_by_bloc = df_by_bloc.rename(columns={"abrev": "Article", "amdt": "Amendement", "nom_groupe": "Auteur·ice", "objet": "Objet", "com": "Commentaire", "avis_com": "Avis commission","avis_gouv": "Avis gouvernement","proposition_vote_amdt": "Proposition de vote", "sort": "Sort"})
            content.append(df2table(df_by_bloc))
            if not "add" in id_article :
                content.append(Paragraph(str(f"Vote : {vote_cleaner(vote)}"), style_vote))
        content.append(Spacer(1, 12))
    return(content)



def numeroter(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    largeur, hauteur = doc.pagesize
    canvas.drawRightString(largeur - 40, 20, f"Page {doc.page}")
    canvas.restoreState()    

def generer_pdf(content):
    buffer = BytesIO()
    pagesize = landscape(A4)
    doc = SimpleDocTemplate(buffer, pagesize=pagesize,leftMargin=0, rightMargin=0, topMargin=10, bottomMargin=30)
                        
    #frame = Frame(10, 10, pagesize[0] - 20, pagesize[1] - 20, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    #doc.addPageTemplates([PageTemplate(id="p", frames=[frame])])
    doc.build(content, onFirstPage=numeroter, onLaterPages=numeroter)
    return buffer.getvalue()


### TEST
#content = generer_content("2026-2027-SCE-155",["2026-2027-SCE-155-2", "2026-2027-SCE-155-41"])
#generer_pdf(content)