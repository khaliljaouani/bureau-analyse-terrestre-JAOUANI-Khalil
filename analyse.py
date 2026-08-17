"""
Bureau d'Analyse Terrestre - reception des releves de la sonde Klaxo-3.

Script complet : telecharge la transmission, la charge, la nettoie, fabrique
une etiquette "canular", entraine un modele, puis verifie que ce modele n'a
pas triche.

Se relance d'une traite dans un dossier vide : python analyse.py
"""

import csv
import os
import re
import sys
import urllib.request
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from scipy.sparse import hstack, csr_matrix

URL = ("https://raw.githubusercontent.com/planetsig/ufo-reports/master/"
       "csv-data/ufo-complete-geocoded-time-standardized.csv")
FICHIER = "releves_klaxo3.csv"

# Le service de transmission a oublie les en-tetes, on a le manifeste a part.
COLONNES = ["datetime", "city", "state", "country", "shape", "duration_seconds",
            "duration_hours_min", "comments", "date_posted", "latitude", "longitude"]

SEED = 42


def titre(n, texte):
    print("\n" + "=" * 70)
    print(f"PHASE {n} : {texte}")
    print("=" * 70)


# ---------------------------------------------------------------------------
# Recuperation de la transmission
# ---------------------------------------------------------------------------
if not os.path.exists(FICHIER):
    print(f"Telechargement de la transmission depuis {URL} ...")
    urllib.request.urlretrieve(URL, FICHIER)
print(f"Transmission locale : {FICHIER} "
      f"({os.path.getsize(FICHIER) / 1024 / 1024:.1f} Mo)")


# ---------------------------------------------------------------------------
# PHASE 1 : ouvrir la caisse
# ---------------------------------------------------------------------------
titre(1, "ouvrir la caisse")

# On lit avec le module csv et non pandas directement : pandas s'arrete a la
# premiere ligne mal formee, alors qu'ici on veut savoir combien il y en a.
lignes_completes = []   # 11 champs, conformes au manifeste
lignes_a_part = []      # nombre de champs different -> mises de cote

with open(FICHIER, encoding="utf-8", errors="replace", newline="") as f:
    for numero, champs in enumerate(csv.reader(f), start=1):
        if len(champs) == len(COLONNES):
            lignes_completes.append(champs)
        else:
            lignes_a_part.append((numero, champs))

total_fichier = len(lignes_completes) + len(lignes_a_part)

print(f"Lignes contenues dans le fichier      : {total_fichier}")
print(f"Lignes chargees (11 champs)           : {len(lignes_completes)}")
print(f"Lignes traitees a part                : {len(lignes_a_part)}")
print(f"Controle : {len(lignes_completes)} + {len(lignes_a_part)} = "
      f"{len(lignes_completes) + len(lignes_a_part)}")

# Ce qu'il y a dans les lignes mises a part : elles portent un champ de trop.
tailles = pd.Series([len(c) for _, c in lignes_a_part]).value_counts()
detail = ", ".join(f"{int(n)} lignes a {int(k)} champs" for k, n in tailles.items())
print(f"\nDetail des lignes a part : {detail}")

numero, exemple = lignes_a_part[0]
print(f"\nExemple de ligne problematique (ligne {numero} du fichier) :")
for i, valeur in enumerate(exemple):
    attendu = COLONNES[i] if i < len(COLONNES) else "*** CHAMP EN TROP ***"
    print(f"   [{i:2d}] {attendu:<20} = {valeur[:60]!r}")

# On recupere ces lignes plutot que de les perdre. Pour savoir OU est le champ
# en trop, on regarde le comportement de chaque position sur les 196 lignes :
#   position 4  : vide sur 196/196          -> c'est le champ surnumeraire
#   position 5  : un nombre sur 196/196     -> duration_seconds
#   position 6  : une forme ou vide (196/196) -> shape
#   position 7  : "5 minutes", "2 hours"    -> duration_hours_min
#   positions 9/10/11 : date, nombre, nombre -> date_posted, latitude, longitude
# Ces lignes ont donc deux defauts : un champ vide insere en position 4, et
# les colonnes shape et duration_seconds ecrites dans l'ordre inverse.
REMAP = [0, 1, 2, 3, 6, 5, 7, 8, 9, 10, 11]
recuperees = 0
for _, champs in lignes_a_part:
    if len(champs) == 12:
        lignes_completes.append([champs[i] for i in REMAP])
        recuperees += 1

print(f"\nLignes reparees et reinjectees : {recuperees}")
print(f"Total finalement en memoire    : {len(lignes_completes)} "
      f"sur {total_fichier} lignes du fichier")

df = pd.DataFrame(lignes_completes, columns=COLONNES)


# ---------------------------------------------------------------------------
# PHASE 2 : rien n'est du bon type
# ---------------------------------------------------------------------------
titre(2, "rien n'est du bon type")

anomalies = []   # (colonne, nature, nombre, origine)

# --- 2.a coordonnees ---------------------------------------------------------
for col in ["latitude", "longitude"]:
    avant = df[col].replace("", np.nan)
    converti = pd.to_numeric(avant, errors="coerce")
    resistantes = avant.notna() & converti.isna()
    valeurs = df.loc[resistantes, col].unique()
    print(f"{col:<18} : {resistantes.sum()} valeur(s) resistent a la conversion "
          f"-> {list(valeurs)[:5]}")
    if resistantes.sum():
        anomalies.append((col, "caractere parasite dans un nombre",
                          int(resistantes.sum()), "service de transmission"))
    df[col] = converti

# Une seule valeur ('33q.200088') suffit a faire lire toute la colonne
# latitude comme du texte : c'est elle qui empechait de tracer la carte.

# --- 2.b duree ---------------------------------------------------------------
avant = df["duration_seconds"].replace("", np.nan)
converti = pd.to_numeric(avant, errors="coerce")
resistantes = avant.notna() & converti.isna()
valeurs_fautives = df.loc[resistantes, "duration_seconds"].tolist()
print(f"{'duration_seconds':<18} : {resistantes.sum()} valeur(s) resistent "
      f"-> {valeurs_fautives}")
anomalies.append(("duration_seconds", "backtick colle au nombre",
                  int(resistantes.sum()), "temoin (faute de frappe)"))
# Le backtick est la touche voisine du 1 : c'est une glissade de doigt.
df["duration_seconds"] = pd.to_numeric(
    avant.str.replace("`", "", regex=False), errors="coerce")

# --- 2.c dates ---------------------------------------------------------------
brut = df["datetime"].replace("", np.nan)
converti = pd.to_datetime(brut, format="%m/%d/%Y %H:%M", errors="coerce")
resistantes = brut.notna() & converti.isna()
exemples = df.loc[resistantes, "datetime"].head(4).tolist()
print(f"{'datetime':<18} : {resistantes.sum()} valeur(s) resistent "
      f"-> {exemples}")
anomalies.append(("datetime", "heure 24:00 (n'existe pas)",
                  int(resistantes.sum()), "service de transmission"))
# 24:00 veut dire minuit : on le relit comme 00:00 du lendemain.
recuperable = brut.where(resistantes).str.replace(" 24:00", " 00:00", regex=False)
rattrapees = pd.to_datetime(recuperable, format="%m/%d/%Y %H:%M",
                            errors="coerce") + pd.Timedelta(days=1)
df["datetime"] = converti.fillna(rattrapees)
print(f"{'':<18}   dont {rattrapees.notna().sum()} relues comme minuit du lendemain")

brut_pub = df["date_posted"].replace("", np.nan)
df["date_posted"] = pd.to_datetime(brut_pub, format="%m/%d/%Y", errors="coerce")
echecs_pub = brut_pub.notna() & df["date_posted"].isna()
print(f"{'date_posted':<18} : {echecs_pub.sum()} valeur(s) resistent")

# --- 2.d valeurs absurdes mais bien typees -----------------------------------
coord_nulles = ((df["latitude"] == 0) & (df["longitude"] == 0)).sum()
print(f"\nCoordonnees exactement (0, 0)  : {coord_nulles} "
      f"(golfe de Guinee : le geocodage a echoue, pas un lieu reel)")
anomalies.append(("latitude/longitude", "coordonnees (0,0) = echec de geocodage",
                  int(coord_nulles), "capteur / geocodage"))

duree_max = df["duration_seconds"].max()
duree_zero = (df["duration_seconds"] == 0).sum()
print(f"Duree maximale rapportee       : {duree_max:,.0f} s "
      f"= {duree_max / 3600 / 24 / 365:.1f} annees d'observation continue")
print(f"Durees egales a 0 seconde      : {duree_zero}")
anomalies.append(("duration_seconds", "durees impossibles (0 s ou plusieurs annees)",
                  int(duree_zero), "temoin"))

print("\nRecapitulatif des anomalies (nature / compte / origine) :")
for col, nature, nombre, origine in anomalies:
    print(f"   - {col:<18} {nature:<45} {nombre:>6}   <- {origine}")

# Valeurs manquantes, une fois les types corrects
print("\nChamps vides par colonne :")
vides = (df.replace("", np.nan).isna().sum())
for col, n in vides[vides > 0].items():
    print(f"   {col:<20} {n:>6}  ({100 * n / len(df):.1f} %)")


# ---------------------------------------------------------------------------
# PHASE 3 : trier les canulars
# ---------------------------------------------------------------------------
titre(3, "fabriquer l'etiquette canular")

# Regle : le Bureau annote lui-meme les temoignages douteux. Ses annotations
# sont ecrites entre doubles parentheses, du type ((HOAX??)) ou
# ((NUFORC Note: Possible hoax?? PD)). On marque canular tout releve dont le
# temoignage porte une de ces marques.
MARQUE_BUREAU = re.compile(r"\(\(\s*(?:hoax|nuforc note:[^)]*hoax)", re.IGNORECASE)

df["canular"] = df["comments"].fillna("").apply(
    lambda t: int(bool(MARQUE_BUREAU.search(t))))

nb_canulars = int(df["canular"].sum())
print(f"Regle : un releve est un canular si le Bureau a colle une marque "
      f"((HOAX)) ou une note NUFORC mentionnant 'hoax' dans le temoignage.")
print(f"Releves marques canulars : {nb_canulars}")
print(f"Proportion               : {100 * nb_canulars / len(df):.2f} % "
      f"({nb_canulars} sur {len(df)})")

# Ce que la regle rate ou attrape a tort
sans_notes = df["comments"].fillna("").apply(
    lambda t: re.sub(r"\(\(.*?\)\)", "", t))
rates = int(sans_notes.str.contains("hoax", case=False).sum())
doute = int(df["comments"].fillna("").str.contains(
    r"\(\(\s*hoax\?\?", case=False, regex=True).sum())
print(f"\nLimites de la regle :")
print(f"   - {rates} temoignages parlent de 'hoax' hors des annotations du "
      f"Bureau : le temoin denonce lui-meme un canular, la regle les ignore.")
print(f"   - {doute} marques sont ecrites '((HOAX??))' avec deux points "
      f"d'interrogation : c'est un soupcon d'analyste, pas une preuve.")
print(f"   - un canular jamais repere par le Bureau reste etiquete 'pas canular'.")


# ---------------------------------------------------------------------------
# Preparation commune aux phases 4, 5 et 6
# ---------------------------------------------------------------------------
df["heure"] = df["datetime"].dt.hour
df["mois"] = df["datetime"].dt.month
df["annee"] = df["datetime"].dt.year
df["delai_publication"] = (df["date_posted"] - df["datetime"]).dt.days
df["longueur_temoignage"] = df["comments"].fillna("").str.len()

y = df["canular"].values
idx_train, idx_test = train_test_split(
    np.arange(len(df)), test_size=0.25, random_state=SEED, stratify=y)
print(f"\nDecoupage : {len(idx_train)} releves d'apprentissage, "
      f"{len(idx_test)} releves de test jamais vus "
      f"(tirage stratifie, graine {SEED}).")


def matrice(colonnes_num, colonnes_cat, avec_texte):
    """Construit la matrice de features a partir des colonnes autorisees."""
    blocs = []
    if colonnes_num:
        num = df[colonnes_num].fillna(-1).values
        blocs.append(csr_matrix(num))
    for col in colonnes_cat:
        muet = pd.get_dummies(df[col].replace("", "inconnu").fillna("inconnu"),
                              prefix=col)
        blocs.append(csr_matrix(muet.values.astype(float)))
    if avec_texte:
        # On vectorise sur le train uniquement, puis on applique au test.
        tfidf = TfidfVectorizer(max_features=3000, lowercase=True)
        tfidf.fit(df["comments"].fillna("").iloc[idx_train])
        blocs.append(tfidf.transform(df["comments"].fillna("")))
    return hstack(blocs).tocsr()


def evaluer(X, titre_modele):
    modele = RandomForestClassifier(
        n_estimators=200, random_state=SEED, n_jobs=-1, class_weight="balanced")
    modele.fit(X[idx_train], y[idx_train])
    pred = modele.predict(X[idx_test])
    rappel = recall_score(y[idx_test], pred, zero_division=0)
    precision = precision_score(y[idx_test], pred, zero_division=0)
    justesse = accuracy_score(y[idx_test], pred)
    print(f"\n{titre_modele}")
    print(f"   Sur 100 canulars reellement presents, le systeme en attrape : "
          f"{100 * rappel:.1f}")
    print(f"   Sur 100 releves signales par le systeme, sont vraiment des "
          f"canulars : {100 * precision:.1f}")
    print(f"   (taux de bonnes reponses global : {100 * justesse:.2f} %)")
    return rappel, precision, justesse


# ---------------------------------------------------------------------------
# PHASE 4 : le premier verdict
# ---------------------------------------------------------------------------
titre(4, "le premier verdict")

NUM = ["duration_seconds", "latitude", "longitude", "heure", "mois", "annee",
       "delai_publication", "longueur_temoignage"]
CAT = ["shape", "country"]

X_tout = matrice(NUM, CAT, avec_texte=True)
print(f"Modele : foret aleatoire, {X_tout.shape[1]} colonnes, "
       "temoignage compris.")
rappel_avant, precision_avant, justesse_avant = evaluer(
    X_tout, "Resultats sur les releves de test (jamais vus a l'apprentissage) :")


# ---------------------------------------------------------------------------
# PHASE 5 : le Conseil ne vous croit pas
# ---------------------------------------------------------------------------
titre(5, "qui savait quoi, et quand")

tableau = [
    ("datetime",           "le temoin",              "le soir de l'observation",   "non"),
    ("city / state",       "le temoin",              "au signalement",             "non"),
    ("country",            "le temoin",              "au signalement",             "non"),
    ("shape",              "le temoin",              "au signalement",             "non"),
    ("duration_seconds",   "le temoin",              "au signalement",             "non"),
    ("duration_hours_min", "le temoin",              "au signalement",             "non"),
    ("latitude/longitude", "le geocodage (capteur)", "au traitement automatique",  "non"),
    ("comments",           "le temoin PUIS un employe du Bureau",
                           "le soir, puis des semaines plus tard",                 "OUI"),
    ("date_posted",        "le Bureau",              "a la publication, apres lecture", "OUI"),
    ("longueur_temoignage", "derive de comments",    "apres annotation",           "OUI"),
    ("delai_publication",  "derive de date_posted",  "apres traitement",           "OUI"),
]
largeur = max(len(c[0]) for c in tableau)
print(f"{'colonne'.ljust(largeur)} | {'qui ecrit':<36} | {'quand':<34} | savait ?")
print("-" * (largeur + 88))
for col, qui, quand, savait in tableau:
    print(f"{col.ljust(largeur)} | {qui:<36} | {quand:<34} | {savait}")

print("\nToute colonne qui repond OUI sort du modele.")
NUM_PROPRE = ["duration_seconds", "latitude", "longitude", "heure", "mois", "annee"]
X_propre = matrice(NUM_PROPRE, CAT, avec_texte=False)
print(f"Modele honnete : {X_propre.shape[1]} colonnes, aucune ecrite apres coup.")
rappel_apres, precision_apres, justesse_apres = evaluer(
    X_propre, "Resultats sur les memes releves de test :")

print("\n--- Les deux nombres, avant et apres ---")
print(f"{'':<38}{'avant':>10}{'apres':>10}")
print(f"{'canulars attrapes sur 100':<38}{100*rappel_avant:>10.1f}"
      f"{100*rappel_apres:>10.1f}")
print(f"{'vrais canulars sur 100 signales':<38}{100*precision_avant:>10.1f}"
      f"{100*precision_apres:>10.1f}")


# ---------------------------------------------------------------------------
# PHASE 6 : le modele le plus bete du Bureau
# ---------------------------------------------------------------------------
titre(6, "le modele du stagiaire")

pred_stagiaire = np.zeros(len(idx_test), dtype=int)   # "jamais un canular"
justesse_stagiaire = accuracy_score(y[idx_test], pred_stagiaire)
rappel_stagiaire = recall_score(y[idx_test], pred_stagiaire, zero_division=0)

print("Systeme du stagiaire : repondre 'ce n'est pas un canular', toujours.")
print(f"   Taux de bonnes reponses du stagiaire   : "
      f"{100 * justesse_stagiaire:.2f} %")
print(f"   Taux de bonnes reponses du vrai modele : "
      f"{100 * justesse_apres:.2f} %")
print(f"   Canulars attrapes par le stagiaire     : "
      f"{100 * rappel_stagiaire:.1f} sur 100")
print(f"   Canulars attrapes par le vrai modele   : "
      f"{100 * rappel_apres:.1f} sur 100")
print(f"\nLe stagiaire ne signale aucun canular : sur les {int(y[idx_test].sum())} "
      f"canulars du jeu de test, il en rate {int(y[idx_test].sum())}.")
print("Mesure a presenter au Conseil : le rappel (canulars attrapes), "
      "pas le taux de bonnes reponses.")

print("\n" + "=" * 70)
print("Fin de l'analyse.")
print("=" * 70)
