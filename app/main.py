from __future__ import annotations

from typing import Dict, List, Optional
import os
import io
import base64
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles



# Créer le dossier static
os.makedirs("static", exist_ok=True)

# modele de reponse

class Indicateur(BaseModel):
    moyenne: Optional[float]
    mediane: Optional[float]
    variance: Optional[float]
    ecart_type: Optional[float]
    taux_reussite: Optional[float]
    effectif: int

class AnalyseResponse(Indicateur):
    """
    Modèle Pydantic pour la réponse de l'analyse des données.
    Inclut les indicateurs statistiques calculés et une liste de graphiques générés.
    """
    graphiques: List[str]
    images: List[str]

class AnalyseResponseAvecUeSpecifique(AnalyseResponse):
    top_data: Dict[str, int]
    flop_data: Dict[str, int]

class PlotInfoResponse(BaseModel):
    """
    Modèle Pydantic pour une réponse générique lors de la génération d'un graphique.
    Fournit des informations sur le type de graphique généré et peut inclure des métadonnées.
    """
    plot_type: str
    message: str = "Graphique généré et affiché avec succès."

# fonction de calcul des indicateurs statistiques

def load_data() -> pd.DataFrame:
    base = os.path.dirname(__file__)
    path = os.path.join(base, "..", "data", "donnee_simulee.csv")
    path = os.path.abspath(path)
    return pd.read_csv(path)


def filtrer_df(df: pd.DataFrame, ue=None, semestre=None, annee=None, cohorte=None) -> pd.DataFrame:
    d = df
    if ue is not None:
        d = d[d["UE"] == ue]
    if semestre is not None:
        d = d[d["Semestre"] == semestre]
    if annee is not None:
        d = d[d["Année"] == annee]
    if cohorte is not None:
        d_mapping = df.groupby('Nom et Prénoms')['Année'].min().reset_index()
        d_mapping.rename(columns={'Année': 'Cohorte'}, inplace=True)
        d = pd.merge(df, d_mapping, on='Nom et Prénoms', how='left')
        d = d[d["Cohorte"] == cohorte]
    return d

def calculer_indicateurs(df :pd.DataFrame) -> Indicateur:
    if df.empty :
        return Indicateur(moyenne=np.nan, mediane=np.nan, variance=np.nan, ecart_type=np.nan, taux_reussite=np.nan, effectif=0)
    return Indicateur(
        moyenne=float(np.average(df['Note'], weights=df['Credit'])),
        mediane=float(df['Note'].median()),
        variance=float(df['Note'].var()),
        ecart_type=float(df['Note'].std()),
        taux_reussite=float(len(df[df['Note'] >= 10]) * 100 / len(df['Note'])),
        effectif=int(len(df['Carte'].unique())),
    )

def Top_ue (df :pd.DataFrame, n=2):
  """
  Identifie les N Unités d'Enseignement (UE) ayant le plus grand nombre de réussites (note >= 10).

  Args:
      df (pd.DataFrame): Le DataFrame contenant les données des notes.
                         Doit avoir les colonnes 'UE' et 'Note'.
      n (int, optional): Le nombre d'UE à retourner. Par défaut, 2.

  Returns:
      pd.Series: Une série Pandas avec les UE et leur nombre de réussites.
  """
  return df.groupby('UE')['Note'].apply(lambda x: (x >= 10).sum()).sort_values(ascending=False).head(n)

def Ue_difficille (df :pd.DataFrame, n=2):
  """
  Identifie les N Unités d'Enseignement (UE) ayant le plus petit nombre d'échecs (note < 10).
  (Note: Le nom de la fonction suggère "difficile", mais le calcul est le moins d'échecs,
  ce qui correspond aux UE "faciles" ou "réussies". Si l'intention est de trouver les UE *les plus difficiles*,
  il faudrait inverser l'ordre de tri pour le nombre d'échecs les plus élevés.)

  Args:
      df (pd.DataFrame): Le DataFrame contenant les données des notes.
                         Doit avoir les colonnes 'UE' et 'Note'.
      n (int, optional): Le nombre d'UE à retourner. Par défaut, 2.

  Returns:
      pd.Series: Une série Pandas avec les UE et leur nombre d'échecs.
  """
  return df.groupby('UE')['Note'].apply(lambda x: (x < 10).sum()).sort_values(ascending=True).head(n)

def boxplot (df :pd.DataFrame) -> str:
  #Figure pour mettre en evidence la distributions des notes
  plt.figure(figsize=(8,6))
  df.boxplot(column='Note', vert = False)

  # Ajouter une ligne pour la moyenne
  moyenne = np.average(df['Note'], weights=df['Credit'])
  plt.axvline(moyenne, color='red', linestyle='dashed', linewidth=2, label=f'Moyenne = {moyenne:.2f}')

  plt.title('Distribution des notes')
  plt.legend()
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


def boxplot_par_sexe (df :pd.DataFrame) -> str:
  #Figure pour relever la disparité entre les sexes
  plt.figure(figsize=(8,6))
  df.boxplot(column='Note', by='Sexe', vert = False)
  plt.title('Distribution des notes par sexe')
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


def histogramme(df :pd.DataFrame) -> str:
  # Figuree pour montrer la distribution des notes par blocs de 5
  plt.figure(figsize=(10, 6))

  plt.hist(df['Note'], bins=[0,5,10,15,20], color='skyblue', edgecolor='black', alpha=0.7)

  # Ajouter une ligne pour la médiane
  mediane = df['Note'].median()
  plt.axvline(mediane, color='green', linestyle='dashed', linewidth=2, label=f'Médiane = {mediane:.2f}')
  # Ajouter une ligne pour la moyenne
  moyenne = np.average(df['Note'], weights=df['Credit'])
  plt.axvline(moyenne, color='red', linestyle='dashed', linewidth=2, label=f'Moyenne = {moyenne:.2f}')

  plt.xlabel('Notes')
  plt.ylabel('Fréquence')
  plt.title('Distribution des Notes avec Moyenne et Médiane', fontsize=14)
  plt.grid(True)
  plt.legend()
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


def donut(df :pd.DataFrame) -> str:
  #Figure pour montrer le taux de reussite
  fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

  # Création des labels et handles pour la légende combinée
  labels_outer = ['Taux_Réussite', 'Taux_Échec']
  labels_inner = ['Réussite Masculin', 'Réussite Féminin','Échec Masculin','Échec Féminin']

  # Graphique extérieur (Taux de Réussite/Échec global)
  wedges_outer, _, autotexts_outer = ax1.pie([len(df[df['Note'] >= 10]), len(df[df['Note'] < 10])],
        autopct='%1.1f%%',
        labels = labels_outer,
        labeldistance = 0.7,
        radius=1.25,
        colors=['green', 'red'],
        counterclock=False,
        pctdistance=0.8,
        wedgeprops=dict(width=0.2, edgecolor='white'),
        startangle=0)

  # Graphique intérieur (Taux de Réussite/Échec par Sexe)
  wedges_inner, _, autotexts_inner = ax1.pie([len(df[(df['Note'] >= 10) & (df['Sexe']=='M')]),
          len(df[(df['Note'] >= 10) & (df['Sexe']=='F')]),
          len(df[(df['Note'] < 10) & (df['Sexe']=='M')]),
          len(df[(df['Note'] < 10) & (df['Sexe']=='F')])],
        autopct='%1.1f%%',
        labels = labels_inner,
        labeldistance = 1.1,
        radius=1.5,
        colors=['lightgreen', 'darkgreen', 'lightcoral', 'darkred'],
        counterclock=False,
        wedgeprops=dict(width=0.3, edgecolor='white'),
        pctdistance=1,
        startangle=0)

  ax1.set(aspect='equal')

  all_labels = labels_outer + labels_inner
  all_wedges = wedges_outer + wedges_inner

  # Afficher la légende dans le deuxième sous-graphique
  ax2.legend(all_wedges, all_labels, title="Légende", loc="center", bbox_to_anchor=(0.5, 0.5), frameon=False)
  ax2.axis('off') # Cacher les axes du sous-graphique de la légende
  ax2.set_title('Taux de Réussite et Échec par Sexe')


  plt.tight_layout()
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


def plot_evolution_moyenne(df :pd.DataFrame) -> str:
  #vizualiser l'evolution de la moyenne
  plt.figure(figsize=(10, 6))
  moyenne_par_semestre = df.groupby('Semestre')['Note'].mean()
  plt.plot(moyenne_par_semestre)
  plt.ylabel('Moyenne par semestre')
  plt.xlabel('semestre')
  plt.title('evolution de la moyennes par semestre')
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


def plot_evolution_taux_reussite_par_sexe(df :pd.DataFrame) -> str:
  #Evaluer les differences entre les sexes
  taux_reussite_par_sexe = df.groupby(['Sexe', 'Semestre'])['Note'].apply(lambda x: (x >= 10).sum() / len(x) * 100)
  taux_reussite_par_sexe_f = taux_reussite_par_sexe.loc['F']
  taux_reussite_par_sexe_m = taux_reussite_par_sexe.loc['M']

  #figure pour la visualisation
  plt.figure(figsize=(10, 6))
  plt.plot(taux_reussite_par_sexe_f)
  plt.plot(taux_reussite_par_sexe_m)
  plt.ylabel('taux_reussite')
  plt.xlabel('semestre')
  plt.title('evolution du taux_reussite par semestre')
  plt.legend(['F', 'M'])
  buf = io.BytesIO()
  plt.savefig(buf, format='png')
  buf.seek(0)
  image_base64 = base64.b64encode(buf.read()).decode('utf-8')
  plt.close()
  return f"data:image/png;base64,{image_base64}"


# initialisation de l'application FastAPI

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Pour le développement ; restreignez en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/analyse-ue", response_model=AnalyseResponse)
async def analyser_donnees(
    ue: Optional[str] = Query(None, description="Filtrer par UE spécifique"),
    annee: Optional[str] = Query(None, description="Filtrer par année"),
):
    """
    Point de terminaison pour analyser les données et obtenir des indicateurs statistiques.
    Permet de filtrer les données par UE, semestre, année et cohorte.
    Retourne les indicateurs statistiques calculés.
    """
    # Charger les données depuis le fichier CSV
    df = load_data()

    # Filtrer les données selon les paramètres fournis
    df_filtre = filtrer_df(df, ue=ue, annee=annee)

    # Calculer les indicateurs statistiques
    indicateurs = calculer_indicateurs(df_filtre)

    # Générer les graphiques
    images = [
        boxplot(df_filtre),
        boxplot_par_sexe(df_filtre),
        histogramme(df_filtre),
        donut(df_filtre),
    ]
   
    # Préparer la réponse
    reponse = AnalyseResponse(**indicateurs.model_dump(), graphiques=[
        "boxplot", 
        "boxplot_par_sexe", 
        "histogramme", 
        "donut", 
    ], images=images)

    return reponse

@app.get("/analyse-semestre", response_model=AnalyseResponseAvecUeSpecifique)
async def analyse_semestre(
    semestre: Optional[int] = Query(None, description="Filtrer par semestre spécifique"),
    annee: Optional[str] = Query(None, description="Filtrer par année"),
):
    """
    Point de terminaison pour analyser les données par semestre et obtenir des indicateurs statistiques.
    Permet de filtrer les données par semestre et année.
    Retourne les indicateurs statistiques calculés ainsi que les données spécifiques aux UE.
    """
    # Charger les données depuis le fichier CSV
    df = load_data()

    # Filtrer les données selon les paramètres fournis
    df_filtre = filtrer_df(df, semestre=semestre, annee=annee)

    # Calculer les indicateurs statistiques
    indicators = calculer_indicateurs(df_filtre)

    # Generate les graphiques
    images = [
        histogramme(df_filtre),
        boxplot(df_filtre),
        boxplot_par_sexe(df_filtre),
        donut(df_filtre),
    ]

    top_data = Top_ue(df_filtre, n=4).to_dict()
    flop_data = Ue_difficille(df_filtre, n=4).to_dict()
    
    # Préparer la réponse
    reponse = AnalyseResponseAvecUeSpecifique(**indicators.model_dump(), top_data=top_data, flop_data=flop_data, graphiques=[
        "histogramme", 
        "boxplot",
        "boxplot_par_sexe",
        "donut",], images=images)

    return reponse

@app.get("/analyse-annee", response_model=AnalyseResponseAvecUeSpecifique)
async def analyse_annee(
    annee: Optional[str] = Query(None, description="Filtrer l'année spécifique"),
    cohorte: Optional[str] = Query(None, description="Filtrer par cohorte spécifique"),
):
    """
    Point de terminaison pour analyser les données par année et obtenir des indicateurs statistiques.
    Permet de filtrer les données par année et cohorte.
    Retourne les indicateurs statistiques calculés ainsi que les données spécifiques aux UE.
    """
    # Charger les données depuis le fichier CSV
    df = load_data()

    # Filtrer les données selon les paramètres fournis
    df_filtre = filtrer_df(df, annee=annee, cohorte=cohorte)

    # Calculer les indicateurs statistiques
    indicators = calculer_indicateurs(df_filtre)

    # Generate les graphiques
    images = [
        histogramme(df_filtre),
        boxplot(df_filtre),
        boxplot_par_sexe(df_filtre),
        donut(df_filtre),
    ]

    top_data = Top_ue(df_filtre, n=5).to_dict()
    flop_data = Ue_difficille(df_filtre, n=5).to_dict()
    
    # Préparer la réponse
    reponse = AnalyseResponseAvecUeSpecifique(**indicators.model_dump(), top_data=top_data, flop_data=flop_data, graphiques=[
        "histogramme", 
        "boxplot",
        "boxplot_par_sexe",
        "donut",], images=images)

    return reponse
   
@app.get("/analyse-cohorte", response_model=AnalyseResponseAvecUeSpecifique)
async def analyse_cohorte(
    cohorte: Optional[str] = Query(None, description="Filtrer par cohorte spécifique"),
):
    """
    Point de terminaison pour analyser les données par cohorte et obtenir des indicateurs statistiques.
    Permet de filtrer les données par cohorte.
    Retourne les indicateurs statistiques calculés ainsi que les données spécifiques aux UE.
    """
    # Charger les données depuis le fichier CSV
    df = load_data()

    # Filtrer les données selon les paramètres fournis
    df_filtre = filtrer_df(df, cohorte=cohorte)

    # Calculer les indicateurs statistiques
    indicators = calculer_indicateurs(df_filtre)

    # Generate les graphiques
    images = [
        plot_evolution_moyenne(df_filtre),
        plot_evolution_taux_reussite_par_sexe(df_filtre),
    ]

    top_data = Top_ue(df_filtre, n=10).to_dict()
    flop_data = Ue_difficille(df_filtre, n=10).to_dict()
    
    # Préparer la réponse
    reponse = AnalyseResponseAvecUeSpecifique(**indicators.model_dump(), top_data=top_data, flop_data=flop_data, graphiques=[
        "evolution_moyenne",
        "evolution_taux_reussite_par_sexe",], images=images)

    return reponse

@app.get("/options")
async def get_options():
    """
    Retourne les options disponibles pour les filtres : UE, Semestre, Année, Cohorte.
    """
    df = load_data()
    options = {
        "ue": sorted(df['UE'].unique().tolist()),
        "semestre": sorted(df['Semestre'].unique().tolist()),
        "annee": sorted(df['Année'].unique().tolist()),
        "cohorte": sorted(df['Année'].unique().tolist()),  # Cohorte basée sur les années
    }
    return options

