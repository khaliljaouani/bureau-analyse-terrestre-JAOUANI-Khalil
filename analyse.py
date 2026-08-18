"""
Bureau d'Analyse Terrestre - releves de la sonde Klaxo-3.

Partie 1-1 (phases 1 a 6)  : charger, typer, fabriquer l'etiquette, un premier
                             modele, et le controle de fuite.
Partie 1-2 (phases 7 a 12) : les six objections du Conseil, chacune corrige un
                             defaut de methode et fait bouger les deux nombres.

Se relance d'une traite dans un dossier vide : python analyse.py
"""

import csv
import os
import re
import urllib.request

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.frozen import FrozenEstimator
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, average_precision_score,
                             precision_score, recall_score)
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder
from scipy.sparse import csr_matrix, hstack

URL = ("https://raw.githubusercontent.com/planetsig/ufo-reports/master/"
       "csv-data/ufo-complete-geocoded-time-standardized.csv")
FICHIER = "releves_klaxo3.csv"
COLONNES = ["datetime", "city", "state", "country", "shape", "duration_seconds",
            "duration_hours_min", "comments", "date_posted", "latitude", "longitude"]
SEED = 42

# Chaque phase pousse ici ses deux nombres, pour le recapitulatif final.
JOURNAL = []


def titre(n, texte):
    print("\n" + "=" * 74)
    print(f"PHASE {n} : {texte}")
    print("=" * 74)


# ===========================================================================
# Recuperation de la transmission
# ===========================================================================
if not os.path.exists(FICHIER):
    print(f"Telechargement de la transmission ...")
    urllib.request.urlretrieve(URL, FICHIER)
print(f"Transmission locale : {FICHIER} "
      f"({os.path.getsize(FICHIER) / 1024 / 1024:.1f} Mo)")


# ===========================================================================
# PHASE 1 : ouvrir la caisse
# ===========================================================================
titre(1, "ouvrir la caisse")

lignes_completes, lignes_a_part = [], []
with open(FICHIER, encoding="utf-8", errors="replace", newline="") as f:
    for numero, champs in enumerate(csv.reader(f), start=1):
        (lignes_completes if len(champs) == 11 else lignes_a_part).append(
            champs if len(champs) == 11 else (numero, champs))

total_fichier = len(lignes_completes) + len(lignes_a_part)
print(f"Lignes contenues dans le fichier : {total_fichier}")
print(f"Lignes chargees (11 champs)      : {len(lignes_completes)}")
print(f"Lignes traitees a part           : {len(lignes_a_part)}")

# Ou est le champ en trop ? Sur les 196 lignes concernees :
#   position 4 vide 196/196 -> champ surnumeraire
#   position 5 nombre 196/196 -> duration_seconds
#   position 6 forme ou vide 196/196 -> shape
#   position 7 "5 minutes", "2 hours" -> duration_hours_min
# Ces lignes ont donc un champ vide insere en position 4 ET les colonnes
# shape / duration_seconds ecrites dans l'ordre inverse.
REMAP = [0, 1, 2, 3, 6, 5, 7, 8, 9, 10, 11]
numero, exemple = lignes_a_part[0]
print(f"\nExemple de ligne problematique (ligne {numero}) :")
print("   " + ",".join(v[:30] for v in exemple)[:150])

for _, champs in lignes_a_part:
    if len(champs) == 12:
        lignes_completes.append([champs[i] for i in REMAP])
print(f"\nLignes reparees et reinjectees : {len(lignes_a_part)}")
print(f"Total en memoire : {len(lignes_completes)} sur {total_fichier}")

df = pd.DataFrame(lignes_completes, columns=COLONNES)


# ===========================================================================
# PHASE 2 : rien n'est du bon type
# ===========================================================================
titre(2, "rien n'est du bon type")

for col in ["latitude", "longitude"]:
    brut = df[col].replace("", np.nan)
    conv = pd.to_numeric(brut, errors="coerce")
    resiste = brut.notna() & conv.isna()
    if resiste.sum():
        print(f"{col:<18} : {resiste.sum()} resiste -> "
              f"{list(df.loc[resiste, col].unique())}")
    df[col] = conv
print("   -> une seule valeur ('33q.200088') suffisait a faire lire toute la "
      "colonne latitude comme du texte : c'est elle qui bloquait la carte.")

brut = df["duration_seconds"].replace("", np.nan)
resiste = brut.notna() & pd.to_numeric(brut, errors="coerce").isna()
print(f"{'duration_seconds':<18} : {resiste.sum()} resiste -> "
      f"{list(df.loc[resiste, 'duration_seconds'])}  (backtick, touche voisine du 1)")
df["duration_seconds"] = pd.to_numeric(
    brut.str.replace("`", "", regex=False), errors="coerce")

brut = df["datetime"].replace("", np.nan)
conv = pd.to_datetime(brut, format="%m/%d/%Y %H:%M", errors="coerce")
resiste = brut.notna() & conv.isna()
print(f"{'datetime':<18} : {resiste.sum()} resiste -> heure 24:00, qui n'existe pas")
rattrape = pd.to_datetime(
    brut.where(resiste).str.replace(" 24:00", " 00:00", regex=False),
    format="%m/%d/%Y %H:%M", errors="coerce") + pd.Timedelta(days=1)
df["datetime"] = conv.fillna(rattrape)
print(f"{'':<18}   dont {rattrape.notna().sum()} relues comme minuit du lendemain")
df["date_posted"] = pd.to_datetime(df["date_posted"].replace("", np.nan),
                                   format="%m/%d/%Y", errors="coerce")

coord_nulles = int(((df["latitude"] == 0) & (df["longitude"] == 0)).sum())
print(f"\nCoordonnees (0,0) : {coord_nulles}  (golfe de Guinee : geocodage rate)")
print(f"Duree maximale    : {df['duration_seconds'].max():,.0f} s "
      f"= {df['duration_seconds'].max() / 86400 / 365:.1f} annees")


# ===========================================================================
# PHASE 3 : fabriquer l'etiquette canular
# ===========================================================================
titre(3, "fabriquer l'etiquette canular")

MARQUE_BUREAU = re.compile(r"\(\(\s*(?:hoax|nuforc note:[^)]*hoax)", re.IGNORECASE)
df["canular"] = df["comments"].fillna("").apply(
    lambda t: int(bool(MARQUE_BUREAU.search(t))))
nb = int(df["canular"].sum())
print(f"Regle : le Bureau a colle une marque ((HOAX)) ou une note NUFORC "
      f"mentionnant 'hoax'.")
print(f"Canulars : {nb}  ({100 * nb / len(df):.2f} %)")

sans_notes = df["comments"].fillna("").str.replace(r"\(\(.*?\)\)", "", regex=True)
print(f"Limites : {int(sans_notes.str.contains('hoax', case=False).sum())} "
      f"temoignages parlent de 'hoax' hors annotation ; "
      f"{int(df['comments'].fillna('').str.contains(r'\(\(\s*hoax\?\?', case=False).sum())} "
      f"marques sont des '((HOAX??))' douteux.")


# ===========================================================================
# PHASE 11 (traitee ici car les phases suivantes s'en servent) : les durees
# ===========================================================================
titre(11, "combien de temps ca a duree")

UNITES = [("week", 604800), ("wk", 604800), ("day", 86400), ("hour", 3600),
          ("hrs", 3600), ("hr", 3600), ("minute", 60), ("mins", 60), ("min", 60),
          ("second", 1), ("secs", 1), ("sec", 1)]
COUPLE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:/\s*(\d+))?\s*([a-z]+)")
CALENDRIER = re.compile(
    r"january|february|march|april|may|june|july|august|september|october|"
    r"november|december|monday|tuesday|wednesday|thursday|friday|saturday|sunday")
MOTS = [("half", 0.5), ("couple", 2), ("few", 3), ("several", 4),
        ("one", 1), ("two", 2), ("three", 3), ("a", 1)]


def duree_depuis_texte(t):
    """Relit ce que le temoin a ecrit a la main : '5 minutes', '1/2 hour'."""
    t = str(t).strip().lower()
    if not t or CALENDRIER.search(t):
        return np.nan          # c'est une date, pas une duree
    valeurs = []
    for m in COUPLE.finditer(t):
        nombre = float(m.group(1))
        if m.group(2) and float(m.group(2)) != 0:
            nombre /= float(m.group(2))
        for unite, mult in UNITES:
            if m.group(3).startswith(unite):
                valeurs.append(nombre * mult)
                break
    if valeurs:
        return float(np.mean(valeurs))
    for mot, v in MOTS:                       # "half an hour", "a few minutes"
        if re.search(r"\b" + mot + r"\b", t):
            for unite, mult in UNITES:
                if unite in t:
                    return v * mult
    return np.nan


secondes = df["duration_seconds"].where(df["duration_seconds"] > 0)
texte = df["duration_hours_min"].apply(duree_depuis_texte)
df["duree"] = secondes.fillna(texte)

print(f"Utilisable via la colonne en secondes seule : {int(secondes.notna().sum())}")
print(f"Recuperee grace a la colonne ecrite a la main : "
      f"{int((secondes.isna() & texte.notna()).sum())}")
print(f"Reste inutilisable : {int(df['duree'].isna().sum())}")

deux = secondes.notna() & texte.notna()
contradiction = deux & (np.maximum(secondes, texte) / np.minimum(secondes, texte) > 2)
print(f"Les deux colonnes se contredisent (facteur > 2) : {int(contradiction.sum())}")
exemple = df.loc[contradiction].iloc[0]
print(f"   exemple : colonne secondes = {exemple['duration_seconds']:.0f} s, "
      f"mais le temoin avait ecrit {exemple['duration_hours_min']!r}")

print(f"Duree mediane : {df['duree'].median():.0f} s")
print(f"Releves annoncant plus d'une journee : {int((df['duree'] > 86400).sum())}")
print("\nLes trois durees les plus longues :")
for _, r in df.nlargest(3, "duree").iterrows():
    print(f"   {r['duree']:>14,.0f} s = {r['duree'] / 86400:>7,.0f} jours "
          f"| le temoin avait ecrit {r['duration_hours_min']!r}")

# Decision : "31 years" n'est pas une observation continue, c'est une periode
# de vie. On plafonne a 24 h et on garde la trace du plafonnement.
df["duree_aberrante"] = (df["duree"] > 86400).astype(int)
df["duree"] = df["duree"].clip(upper=86400)
print(f"\nDecision : plafonnement a 24 h, avec une colonne temoin "
      f"'duree_aberrante' ({int(df['duree_aberrante'].sum())} releves).")
print(f"Mediane apres plafonnement : {df['duree'].median():.0f} s "
      f"(la mediane ne bouge pas : elle est robuste, c'est la moyenne qui "
      f"aurait saute)")


# ===========================================================================
# PHASE 7 : plusieurs temoins, un seul evenement
# ===========================================================================
titre(7, "plusieurs temoins, un seul evenement")

# Deux relevÃ©s parlent du mÃªme Ã©vÃ©nement s'ils partagent le meme jour
# d'observation, la meme ville et le meme etat.
df["evenement"] = (df["datetime"].dt.date.astype(str) + " | "
                   + df["city"].str.strip().str.lower() + " | "
                   + df["state"].str.strip().str.lower())
tailles = df["evenement"].value_counts()
multi = tailles[tailles > 1]
print("Colonnes utilisees pour reconnaitre un evenement : "
      "jour d'observation + ville + etat.")
print(f"Evenements distincts                  : {len(tailles)}")
print(f"Evenements signales par plus d'un temoin : {len(multi)}")
print(f"Nombre de temoins du plus gros        : {int(tailles.max())} "
      f"-> {tailles.idxmax()}")
print(f"Releves appartenant a un evenement multi-temoins : {int(multi.sum())}")

# Combien de relevÃ©s etaient a cheval sur les deux cotes dans la decoupe d'hier
i_tr, i_te = train_test_split(np.arange(len(df)), test_size=0.25,
                              random_state=SEED, stratify=df["canular"])
cote = pd.Series("test", index=df.index)
cote.iloc[i_tr] = "train"
repartis = df.groupby("evenement")["canular"].size().index[
    df.groupby("evenement").apply(lambda g: cote.loc[g.index].nunique() > 1,
                                  include_groups=False).values]
a_cheval = int(df["evenement"].isin(repartis).sum())
print(f"\nDans la decoupe aleatoire d'hier, {a_cheval} releves appartenaient a un "
      f"evenement reparti des deux cotes.")

# Temoignages recopies mot pour mot
textes = df["comments"].str.strip()
doublons = textes[textes != ""].duplicated(keep=False)
print(f"Temoignages recopies mot pour mot : {int(doublons.sum())} lignes "
      f"({int(textes[textes != ''].duplicated().sum())} lignes en trop). "
      f"On les garde mais leur evenement les tient du meme cote.")

print(f"\nUn evenement entier, tous ses temoins alignes ({tailles.idxmax()}) :")
gros = df[df["evenement"] == tailles.idxmax()]
for _, r in gros.head(5).iterrows():
    print(f"   {r['datetime']} | {r['shape']:<10} | {str(r['comments'])[:52]}")
print(f"   ... et {len(gros) - 5} autres temoins du meme evenement")

groupes = df["evenement"].values
gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=SEED)
idx_train, idx_test = next(gss.split(df, df["canular"], groups=groupes))
print(f"\nNouvelle decoupe par evenement : {len(idx_train)} apprentissage / "
      f"{len(idx_test)} test, aucun evenement a cheval.")


# ===========================================================================
# Outils de mesure
# ===========================================================================
def deux_nombres(pipeline, colonnes, i_tr, i_te, etiquette, commentaire=""):
    """Entraine, choisit son seuil, mesure sur le test, note au journal.

    A 0,8 % de canulars, le seuil naturel de 0,5 ne declenche presque jamais :
    le modele repondrait "pas un canular" quasiment partout. On choisit donc le
    seuil sur une validation interne DECOUPEE DANS L'APPRENTISSAGE (le dernier
    quart, dans l'ordre du temps). Le test n'intervient jamais dans ce choix.
    """
    X, y = df[colonnes], df["canular"].values
    coupe = int(len(i_tr) * 0.75)
    i_ap, i_val = i_tr[:coupe], i_tr[coupe:]

    pipeline.fit(X.iloc[i_ap], y[i_ap])
    proba_val = pipeline.predict_proba(X.iloc[i_val])[:, 1]
    meilleur, meilleur_f1 = 0.5, -1.0
    for seuil in np.unique(np.quantile(proba_val, np.linspace(0.90, 0.999, 40))):
        p = (proba_val >= seuil).astype(int)
        r = recall_score(y[i_val], p, zero_division=0)
        pr = precision_score(y[i_val], p, zero_division=0)
        f1 = 0 if r + pr == 0 else 2 * r * pr / (r + pr)
        if f1 > meilleur_f1:
            meilleur, meilleur_f1 = float(seuil), f1

    pipeline.fit(X.iloc[i_tr], y[i_tr])          # reapprentissage sur tout le train
    proba_test = pipeline.predict_proba(X.iloc[i_te])[:, 1]
    pred = (proba_test >= meilleur).astype(int)
    rappel = 100 * recall_score(y[i_te], pred, zero_division=0)
    precision = 100 * precision_score(y[i_te], pred, zero_division=0)
    justesse = 100 * accuracy_score(y[i_te], pred)
    ap = 100 * average_precision_score(y[i_te], proba_test)
    print(f"\n   Sur 100 canulars presents, attrapes  : {rappel:.1f}")
    print(f"   Sur 100 releves signales, vrais      : {precision:.1f}")
    print(f"   (seuil {meilleur:.3f} choisi sur la validation interne | "
          f"bonnes reponses {justesse:.2f} % | canulars dans le test "
          f"{100 * y[i_te].mean():.2f} % | precision moyenne {ap:.1f})")
    JOURNAL.append((etiquette, rappel, precision, commentaire))
    return pipeline, rappel, precision


def foret():
    return RandomForestClassifier(n_estimators=200, random_state=SEED,
                                  n_jobs=-1, class_weight="balanced")


# ===========================================================================
# PHASE 4 : le premier verdict (methode d'hier, avec le temoignage)
# ===========================================================================
titre(4, "le premier verdict (rappel de la partie 1-1)")

def matrice_hier(indices_train):
    blocs = [csr_matrix(df[["duration_seconds", "latitude", "longitude"]]
                        .fillna(-1).values)]
    tfidf = TfidfVectorizer(max_features=3000)
    tfidf.fit(df["comments"].fillna("").iloc[indices_train])
    blocs.append(tfidf.transform(df["comments"].fillna("")))
    return hstack(blocs).tocsr()


y = df["canular"].values


def modele_d_hier(a, b):
    """Le modele de la partie 1-1 : temoignage compris, donc avec la fuite."""
    X = matrice_hier(a)
    m = foret().fit(X[a], y[a])
    p = m.predict(X[b])
    return (100 * recall_score(y[b], p, zero_division=0),
            100 * precision_score(y[b], p, zero_division=0))


r4a, p4a = modele_d_hier(i_tr, i_te)               # decoupe aleatoire d'hier
r4b, p4b = modele_d_hier(idx_train, idx_test)      # decoupe par evenement
print("Le meme modele (temoignage compris), sous les deux decoupes :")
print(f"{'':<34}{'attrapes':>10}{'vrais':>9}")
print(f"{'decoupe aleatoire (hier)':<34}{r4a:>10.1f}{p4a:>9.1f}")
print(f"{'decoupe par evenement (phase 7)':<34}{r4b:>10.1f}{p4b:>9.1f}")
print("   -> l'ecart est ce que les temoins d'un meme evenement offraient au "
      "modele : reconnaitre au lieu de detecter.")
JOURNAL.append(("4. decoupe aleatoire, temoignage compris (fuite)", r4a, p4a,
                "l'etiquette est extraite du temoignage"))
JOURNAL.append(("7. decoupe par evenement, temoignage compris", r4b, p4b,
                "les temoins d'un meme evenement restent du meme cote"))


# ===========================================================================
# PHASE 5 : sans les colonnes ecrites apres coup
# ===========================================================================
titre(5, "sans les colonnes ecrites apres coup")

print("Colonnes ecrites APRES que le Bureau ait su : comments, date_posted, "
      "et tout ce qui en derive -> elles sortent.")
BASE = ["duree", "latitude", "longitude", "shape", "country"]
socle = ColumnTransformer([
    ("num", SimpleImputer(strategy="median"), ["duree", "latitude", "longitude"]),
    ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30),
     ["shape", "country"]),
])
_, r5, p5 = deux_nombres(Pipeline([("prep", socle), ("modele", foret())]),
                         BASE, i_tr, i_te,
                         "5. sans les colonnes ecrites apres coup",
                         "on retire la fuite : le vrai niveau apparait")


# ===========================================================================
# PHASE 6 : le modele du stagiaire
# ===========================================================================
titre(6, "le modele du stagiaire")

pred_stagiaire = np.zeros(len(i_te), dtype=int)
print(f"Stagiaire ('jamais un canular') : "
      f"{100 * accuracy_score(y[i_te], pred_stagiaire):.2f} % de bonnes reponses, "
      f"0 canular attrape sur {int(y[i_te].sum())}.")
print("Mesure a presenter au Conseil : le rappel, pas le taux de bonnes reponses.")


# ===========================================================================
# PHASE 8 : l'ordre des choses
# ===========================================================================
titre(8, "l'ordre des choses")

# Deux dates possibles. On coupe sur date_posted : c'est l'ordre dans lequel le
# Bureau decouvre les dossiers. Couper sur la date d'observation ferait entrer
# dans l'apprentissage des dossiers publies en 2014 (une observation de 1950
# signalee recemment) : l'ordre de l'information ne serait pas respecte.
ordre = df["date_posted"].fillna(df["datetime"])
coupure = ordre.quantile(0.75)
i_tr_t = np.where(ordre <= coupure)[0]
i_te_t = np.where(ordre > coupure)[0]
print(f"Date de coupure (quantile 75 % de date_posted) : {coupure.date()}")
print(f"Avant la coupure : {len(i_tr_t)} releves, "
      f"{100 * y[i_tr_t].mean():.2f} % de canulars")
print(f"Apres la coupure : {len(i_te_t)} releves, "
      f"{100 * y[i_te_t].mean():.2f} % de canulars")

print("\nProportion de canulars par annee de publication :")
par_an = df.groupby(df["date_posted"].dt.year)["canular"].agg(["size", "mean"])
for annee, ligne in par_an[par_an["size"] > 500].iterrows():
    print(f"   {int(annee)} : {int(ligne['size']):5d} releves, "
          f"{100 * ligne['mean']:.2f} % de canulars")
print("   -> l'etiquette ne mesure pas les canulars, elle mesure l'activite "
      "d'annotation du Bureau.")

deux_nombres(Pipeline([("prep", socle), ("modele", foret())]),
             BASE, i_tr_t, i_te_t, "8. decoupe dans l'ordre du temps",
             "le passe n'a plus le droit de lire l'avenir")


# ===========================================================================
# PHASE 9 : les cases vides
# ===========================================================================
titre(9, "les cases vides")

vides = df[COLONNES].replace("", np.nan).isna().sum().sort_values(ascending=False)
trois = list(vides.head(3).index)
print(f"Les trois colonnes les plus trouees : {trois}\n")
print(f"{'colonne':<22}{'trou -> canulars':>20}{'rempli -> canulars':>22}")
for col in trois:
    trou = df[col].replace("", np.nan).isna()
    print(f"{col:<22}{100 * y[trou.values].mean():>17.2f} %"
          f"{100 * y[~trou.values].mean():>19.2f} %")
print("\nUn trou n'est pas neutre : les releves troues sont plus souvent des "
      "canulars.")

for col in trois:
    df[f"{col}_absent"] = df[col].replace("", np.nan).isna().astype(int)
TEMOINS = [f"{c}_absent" for c in trois]
print(f"Traitement : on bouche (mediane / categorie 'inconnu') MAIS on ajoute "
      f"{TEMOINS} pour que le modele sache qu'il y avait un trou.")

socle9 = ColumnTransformer([
    ("num", SimpleImputer(strategy="median"), ["duree", "latitude", "longitude"]),
    ("temoins", "passthrough", TEMOINS),
    ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30),
     ["shape", "country"]),
])
deux_nombres(Pipeline([("prep", socle9), ("modele", foret())]),
             BASE + TEMOINS, i_tr_t, i_te_t, "9. la trace des trous est gardee",
             "boucher un trou et effacer sa trace sont deux choses differentes")


# ===========================================================================
# PHASE 12 : la ville et l'heure
# ===========================================================================
titre(12, "la ville et l'heure")

villes = df["city"].str.strip().str.lower().replace("", np.nan)
compte = villes.value_counts()
print(f"Villes distinctes : {len(compte)}")
print(f"Villes n'apparaissant qu'une seule fois : {int((compte == 1).sum())}")
print("Regle : on ne garde une ville que si elle apparait au moins 30 fois "
      "dans l'apprentissage ; toutes les autres tombent dans 'ville_rare'.")

# Formes : 29 au depart, deux paires designent la meme chose
df["shape_propre"] = (df["shape"].str.strip().str.lower().replace("", "inconnu")
                      .replace({"round": "circle", "changed": "changing"}))
avant_formes = df["shape"].str.strip().str.lower().replace("", np.nan).nunique()
print(f"\nFormes : {avant_formes} au depart -> "
      f"{df['shape_propre'].nunique()} apres fusion de round/circle et "
      f"changed/changing ; les formes vues moins de 30 fois seront regroupees.")

# L'heure est cyclique : 23 h et 0 h sont voisines.
df["heure"] = df["datetime"].dt.hour.fillna(12)
df["ville"] = villes.fillna("inconnu")


def heure_cyclique(X):
    h = X["heure"].values.astype(float)
    return np.c_[np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)]


def distance(h1, h2):
    a = np.array([np.sin(2 * np.pi * h1 / 24), np.cos(2 * np.pi * h1 / 24)])
    b = np.array([np.sin(2 * np.pi * h2 / 24), np.cos(2 * np.pi * h2 / 24)])
    return float(np.linalg.norm(a - b))


print(f"\nDistance 23 h -> 0 h  : {distance(23, 0):.4f}")
print(f"Distance 23 h -> 20 h : {distance(23, 20):.4f}")
print(f"   -> 23 h est bien {distance(23, 20) / distance(23, 0):.1f} fois plus "
      f"proche de minuit que de 20 h.")

COLS_FINALES = BASE[:3] + ["shape_propre", "country", "ville"] + TEMOINS + \
    ["heure", "duree_aberrante"]
socle12 = ColumnTransformer([
    ("num", SimpleImputer(strategy="median"), ["duree", "latitude", "longitude"]),
    ("temoins", "passthrough", TEMOINS + ["duree_aberrante"]),
    ("heure", FunctionTransformer(heure_cyclique, feature_names_out="one-to-one"),
     ["heure"]),
    ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30),
     ["shape_propre", "country"]),
    ("ville", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30),
     ["ville"]),
])

largeur_naive = len(compte) + df["shape_propre"].nunique() + 24
pipeline_final = Pipeline([("prep", socle12), ("modele", foret())])
pipeline_final, r12, p12 = deux_nombres(
    pipeline_final, COLS_FINALES, i_tr_t, i_te_t,
    "12. ville regroupee + heure cyclique",
    "un tableau large ne vaut pas un tableau utile")
largeur_reelle = pipeline_final.named_steps["prep"].transform(
    df[COLS_FINALES].iloc[i_tr_t]).shape[1]
print(f"\nLargeur du tableau : {largeur_naive} colonnes si une colonne par ville "
      f"-> {largeur_reelle} colonnes avec le regroupement.")


# ===========================================================================
# PHASE 10 : la chaine de traitement du Bureau
# ===========================================================================
titre(10, "la chaine de traitement du Bureau")

print("Tout ce qui s'apprend depuis les donnees (mediane, categories, "
      "vocabulaire) est calcule dans le Pipeline, donc sur l'apprentissage "
      "seul : aucun calcul appris ne precede la decoupe.")
print(f"Canulars dans l'apprentissage : {100 * y[i_tr_t].mean():.2f} % "
      f"({int(y[i_tr_t].sum())} sur {len(i_tr_t)})")
print(f"Canulars dans le test         : {100 * y[i_te_t].mean():.2f} % "
      f"({int(y[i_te_t].sum())} sur {len(i_te_t)})")

# Un releve invente a la main traverse toute la chaine en un seul appel.
releve_neuf = pd.DataFrame([{
    "duree": 300.0, "latitude": 41.57, "longitude": -87.79,
    "shape_propre": "triangle", "country": "us", "ville": "tinley park",
    "country_absent": 0, "state_absent": 0, "duration_hours_min_absent": 0,
    "heure": 23, "duree_aberrante": 0,
}])[COLS_FINALES]
proba = pipeline_final.predict_proba(releve_neuf)[0, 1]
verdict = pipeline_final.predict(releve_neuf)[0]
print("\nDemonstration : un releve neuf, invente a la main, entre d'un cote :")
print("   triangle, Tinley Park, 23 h, 300 secondes")
print(f"   -> le systeme repond : "
      f"{'CANULAR' if verdict else 'pas un canular'} "
      f"(probabilite de canular {proba:.3f})")
print("   Aucune etape n'a ete retapee a la main : un seul appel.")


# ===========================================================================
# PHASE 13 : la facture du Bureau
# ===========================================================================
titre(13, "la facture du Bureau")

COUT_CANULAR_RATE = 30      # une equipe part travailler sur du vent
COUT_FAUSSE_ALERTE = 2      # le Bureau perd une observation utile

X_test = df[COLS_FINALES].iloc[i_te_t]
y_test = y[i_te_t]
proba_test = pipeline_final.predict_proba(X_test)[:, 1]


def facture(seuil, proba=proba_test, cible=y_test):
    """Coût en crédits d'une frontière donnée, selon la grille du Conseil."""
    marque = proba >= seuil
    rates = int(((cible == 1) & ~marque).sum())        # canulars laisses passer
    fausses = int(((cible == 0) & marque).sum())       # honnetes marques a tort
    return rates * COUT_CANULAR_RATE + fausses * COUT_FAUSSE_ALERTE, rates, fausses


candidats = np.unique(np.concatenate([
    np.linspace(0, 1, 2001),                  # grille fine, complete
    np.quantile(proba_test, np.linspace(0, 1, 400)),
    [0.5]]))
couts = np.array([facture(s)[0] for s in candidats])
i_min = int(np.argmin(couts))
seuil_retenu = float(candidats[i_min])

cout_defaut, rates_defaut, fausses_defaut = facture(0.5)
cout_retenu, rates_retenu, fausses_retenu = facture(seuil_retenu)
# Reference : le systeme du stagiaire, qui ne signale jamais rien.
cout_rien = int(y_test.sum()) * COUT_CANULAR_RATE

print(f"Grille du Conseil : {COUT_CANULAR_RATE} credits par canular laisse "
      f"passer, {COUT_FAUSSE_ALERTE} credits par fausse alerte.")
print(f"\n{'frontiere':>12}{'canulars rates':>17}{'fausses alertes':>18}{'facture':>12}")
for s in [0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50, 0.70, 0.90]:
    c, r, f_ = facture(s)
    print(f"{s:>12.2f}{r:>17d}{f_:>18d}{c:>12d}")
print(f"{seuil_retenu:>12.4f}{rates_retenu:>17d}{fausses_retenu:>18d}"
      f"{cout_retenu:>12d}   <- frontiere la moins chere")

print(f"\nFacture a la frontiere par defaut (0.5) : {cout_defaut} credits")
print(f"Facture a la frontiere retenue ({seuil_retenu:.4f}) : {cout_retenu} credits")
print(f"Ecart : {cout_defaut - cout_retenu} credits economises")
print(f"\nReference : ne rien signaler du tout coute {cout_rien} credits "
      f"({int(y_test.sum())} canulars x {COUT_CANULAR_RATE}).")
print(f"Notre meilleure frontiere fait economiser {cout_rien - cout_retenu} "
      f"credits par rapport a ce systeme qui ne fait rien, soit "
      f"{100 * (cout_rien - cout_retenu) / cout_rien:.1f} %.")
print("\nCe que dit ce calcul : pour qu'un signalement soit rentable, il faut "
      "qu'un canular attrape\ncoute moins de 15 fausses alertes, c'est-a-dire "
      "une precision superieure a 1/16 = 6.25 %.\nNotre modele ne depasse ce "
      "seuil que tout en haut de ses probabilites, la ou il ne signale\nqu'une "
      "poignee de releves. Il est donc a peine rentable, et le Conseil doit le "
      "savoir.")

# Frontiere operationnelle : le Bureau accepte de relire 5 % des releves.
# C'est un budget d'analystes, pas un optimum mathematique, et il donne un
# volume mesurable pour les phases 15 a 17.
BUDGET = 0.05
seuil_operationnel = float(np.quantile(proba_test, 1 - BUDGET))
c_op, r_op, f_op = facture(seuil_operationnel)
print(f"\nFrontiere operationnelle (le Bureau relit {100 * BUDGET:.0f} % des "
      f"releves) : {seuil_operationnel:.4f}")
print(f"   {int(y_test.sum()) - r_op} canulars attrapes, {f_op} fausses alertes, "
      f"facture {c_op} credits")
print("   C'est cette frontiere qui sert aux phases 15 a 17 : la frontiere la "
      "moins chere ne\n   signale presque rien, elle ne permet donc rien de "
      "mesurer.")


# ===========================================================================
# PHASE 14 : une promesse a 80 %
# ===========================================================================
titre(14, "une promesse a 80 %")


def tableau_tranches(proba, cible, n=8, titre_tab=""):
    """Ce que le systeme annonce vs ce qui se produit vraiment, par tranche.
    Tranches d'effectif egal : elles restent lisibles meme quand toutes les
    probabilites sont tassees en bas."""
    rangs = pd.qcut(pd.Series(proba).rank(method="first"), n, labels=False)
    print(f"\n{titre_tab}")
    print(f"{'tranche':<10}{'probabilites':<22}{'releves':>9}{'annonce':>10}{'observe':>10}")
    ecarts = []
    for t in range(n):
        dedans = (rangs == t).values
        if dedans.sum() < 30:
            continue
        annonce, observe = proba[dedans].mean(), cible[dedans].mean()
        ecarts.append((annonce - observe) * dedans.sum())
        borne = f"[{proba[dedans].min():.4f} ; {proba[dedans].max():.4f}]"
        print(f"{t + 1:<10}{borne:<22}{int(dedans.sum()):>9d}"
              f"{100 * annonce:>9.2f}%{100 * observe:>9.2f}%")
    biais = sum(ecarts) / len(proba)
    sens = ("TROP CONFIANT (il annonce plus de canulars qu'il n'en trouve)"
            if biais > 0 else
            "TROP PRUDENT (il annonce moins de canulars qu'il n'en trouve)")
    print(f"   -> sens de l'erreur : {sens}  (biais moyen {biais:+.4f})")
    return biais


biais_avant = tableau_tranches(proba_test, y_test,
                               titre_tab="AVANT correction (foret brute) :")

# Correction : on recalibre sur une partie de l'apprentissage jamais utilisee
# pour ajuster les arbres. La calibration ne voit jamais le test.
coupe = int(len(i_tr_t) * 0.75)
i_modele, i_calib = i_tr_t[:coupe], i_tr_t[coupe:]
socle_cal = clone(socle12)
foret_cal = Pipeline([("prep", socle_cal), ("modele", foret())])
foret_cal.fit(df[COLS_FINALES].iloc[i_modele], y[i_modele])
calibre = CalibratedClassifierCV(FrozenEstimator(foret_cal), method="isotonic")
calibre.fit(df[COLS_FINALES].iloc[i_calib], y[i_calib])
proba_calibree = calibre.predict_proba(X_test)[:, 1]

biais_apres = tableau_tranches(proba_calibree, y_test,
                               titre_tab="APRES correction (calibration isotonique) :")
print(f"\nBiais moyen : {biais_avant:+.4f} avant, {biais_apres:+.4f} apres.")


# ===========================================================================
# PHASE 15 : deux analystes, deux chiffres
# ===========================================================================
titre(15, "deux analystes, deux chiffres")

print(f"Taille de la partie test : {len(i_te_t)} releves")
print(f"Canulars reellement presents dedans : {int(y_test.sum())}")
print("Les deux nombres se calculent entierement sur cette poignee de relevés.\n")

N_DECOUPES = 10
rappels, precisions, aps = [], [], []
groupes_tous = df["evenement"].values
for graine in range(N_DECOUPES):
    gs = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=graine)
    a, b = next(gs.split(df, y, groups=groupes_tous))
    p = Pipeline([("prep", clone(socle12)),
                  ("modele", RandomForestClassifier(
                      n_estimators=100, random_state=SEED, n_jobs=-1,
                      class_weight="balanced"))])
    p.fit(df[COLS_FINALES].iloc[a], y[a])
    pr = p.predict_proba(df[COLS_FINALES].iloc[b])[:, 1]
    # meme regle que la frontiere operationnelle : on relit 5 % des releves
    seuil_b = float(np.quantile(pr, 1 - BUDGET))
    marque = pr >= seuil_b
    vrais = int(((y[b] == 1) & marque).sum())
    rappels.append(100 * vrais / max(int(y[b].sum()), 1))
    precisions.append(100 * vrais / max(int(marque.sum()), 1))
    aps.append(100 * average_precision_score(y[b], pr))
    print(f"   decoupe {graine:2d} : {int(y[b].sum()):3d} canulars dans le test | "
          f"attrapes {rappels[-1]:5.1f} | vrais {precisions[-1]:5.1f} | "
          f"precision moyenne {aps[-1]:5.2f}")

print(f"\nSur {N_DECOUPES} decoupes differentes :")
print(f"   canulars attrapes : {np.mean(rappels):.1f} "
      f"[{min(rappels):.1f} ; {max(rappels):.1f}]")
print(f"   vrais canulars    : {np.mean(precisions):.1f} "
      f"[{min(precisions):.1f} ; {max(precisions):.1f}]")
print(f"   precision moyenne : {np.mean(aps):.2f} "
      f"[{min(aps):.2f} ; {max(aps):.2f}]   (taux de base : "
      f"{100 * y.mean():.2f})")
print(f"\nReponse au Conseil : l'ecart entre 0,31 et 0,34 est plus petit que la "
      f"largeur de nos propres fourchettes\n   (ici {max(rappels) - min(rappels):.1f} "
      f"points d'amplitude sur le rappel, avec seulement {int(y_test.sum())} "
      f"canulars dans le test) :\n   les deux analystes ont mesure la meme chose.")


# ===========================================================================
# PHASE 16 : trois dossiers sur le bureau
# ===========================================================================
titre(16, "trois dossiers sur le bureau")

# On se place a la frontiere operationnelle : c'est elle qui produit des
# decisions en volume, donc des dossiers a defendre.
marques = np.where(proba_test >= seuil_operationnel)[0]
forte = int(marques[np.argmax(proba_test[marques])])
tout_juste = int(marques[np.argmin(proba_test[marques])])
rates_idx = np.where((y_test == 1) & (proba_test < seuil_operationnel))[0]
rate = int(rates_idx[np.argmax(proba_test[rates_idx])]) if len(rates_idx) else None

MEDIANES = df[COLS_FINALES].iloc[i_tr_t].median(numeric_only=True)
MODES = {c: df[c].iloc[i_tr_t].mode()[0]
         for c in COLS_FINALES if c not in MEDIANES.index}


def expliquer(pos, etiquette):
    """Explication de dossier : on neutralise une colonne a la fois et on
    regarde de combien la probabilite bouge pour CE releve."""
    ligne = X_test.iloc[[pos]]
    base = pipeline_final.predict_proba(ligne)[0, 1]
    v = ligne.iloc[0]
    print(f"\n--- {etiquette} ---")
    print(f"   releve n {int(i_te_t[pos])} | probabilite {base:.4f} | "
          f"vrai etat : {'CANULAR' if y_test[pos] else 'pas un canular'}")
    duree_lisible = "inconnue" if pd.isna(v["duree"]) else f"{v['duree']:.0f} s"
    print(f"   {v['ville']} ({v['country']}), forme {v['shape_propre']}, "
          f"{int(v['heure'])} h, duree {duree_lisible}")
    effets = []
    for col in COLS_FINALES:
        copie = ligne.copy()
        copie[col] = MEDIANES[col] if col in MEDIANES.index else MODES[col]
        effets.append((base - pipeline_final.predict_proba(copie)[0, 1], col))
    effets.sort(key=lambda t: -abs(t[0]))
    for effet, col in effets[:4]:
        print(f"      {col:<26}{effet:+.4f}  "
              f"{'pousse VERS canular' if effet > 0 else 'retient'}")


expliquer(forte, "Dossier 1 : marque canular avec forte confiance")
expliquer(int(tout_juste), "Dossier 2 : tout juste au-dessus de la frontiere")
if rate is not None:
    expliquer(rate, "Dossier 3 : un canular laisse passer")

print("\n--- L'ensemble : on abime une colonne a la fois (permutation) ---")
imp = permutation_importance(
    pipeline_final, X_test, y_test, n_repeats=3, random_state=SEED,
    scoring="average_precision", n_jobs=-1)
classement = sorted(zip(imp.importances_mean, COLS_FINALES), reverse=True)
for score, col in classement:
    print(f"   {col:<28}{score:+.5f}")
print("   Ce qui ne fait rien chuter ne servait a rien.")


# ===========================================================================
# PHASE 17 : l'angle mort du Bureau
# ===========================================================================
titre(17, "l'angle mort du Bureau")

pays = df["country"].str.strip().str.lower().replace("", "inconnu")
ZONES = {"us": "Etats-Unis", "ca": "Canada", "gb": "Royaume-Uni",
         "au": "Australie", "de": "Allemagne"}
zone = pays.map(ZONES).fillna("inconnu / autre")
zone_test = zone.iloc[i_te_t].values

print(f"Part des Etats-Unis dans la transmission : "
      f"{100 * (pays == 'us').mean():.1f} %\n")
print(f"{'zone':<20}{'releves':>9}{'canulars':>10}{'% canulars':>12}"
      f"{'attrapes':>10}{'vrais':>8}")
marque_test = proba_test >= seuil_operationnel
for nom in sorted(set(zone_test), key=lambda z: -(zone_test == z).sum()):
    dedans = zone_test == nom
    cible, marq = y_test[dedans], marque_test[dedans]
    vrais = int(((cible == 1) & marq).sum())
    rap = 100 * vrais / max(int(cible.sum()), 1)
    pre = 100 * vrais / max(int(marq.sum()), 1)
    print(f"{nom:<20}{int(dedans.sum()):>9d}{int(cible.sum()):>10d}"
          f"{100 * cible.mean():>11.2f}%{rap:>10.1f}{pre:>8.1f}")
vrais_g = int(((y_test == 1) & marque_test).sum())
print(f"{'GLOBAL':<20}{len(y_test):>9d}{int(y_test.sum()):>10d}"
      f"{100 * y_test.mean():>11.2f}%"
      f"{100 * vrais_g / max(int(y_test.sum()), 1):>10.1f}"
      f"{100 * vrais_g / max(int(marque_test.sum()), 1):>8.1f}")
print("\nDecision : une seule frontiere pour toutes les zones. Les zones hors "
      "Etats-Unis pesent trop peu\n(quelques dizaines de canulars au mieux) pour "
      "qu'une frontiere par zone soit mesurable : la phase 15\na montre qu'avec "
      "si peu de canulars, la fourchette est plus large que l'ecart qu'on "
      "voudrait exploiter.")


# ===========================================================================
# PHASE 18 : la transmission d'archive
# ===========================================================================
titre(18, "la transmission d'archive")

print("Proportion de canulars, annee par annee (publication) :")
par_an = df.groupby(df["date_posted"].dt.year)["canular"].agg(["size", "mean"])
for annee, ligne in par_an.iterrows():
    if ligne["size"] >= 200:
        barre = "#" * int(round(100 * ligne["mean"] * 8))
        print(f"   {int(annee)} : {int(ligne['size']):5d} releves "
              f"{100 * ligne['mean']:5.2f} % {barre}")
print("   La courbe n'est pas plate : la regle d'annotation du Bureau a bouge.")

# L'epreuve : les plus anciens vers les plus recents
mediane_date = df["date_posted"].quantile(0.5)
i_vieux = np.where(df["date_posted"] <= mediane_date)[0]
i_recent = np.where(df["date_posted"] > mediane_date)[0]
print(f"\nEpreuve ancien -> recent (coupure a {mediane_date.date()}) :")
print(f"   apprentissage : {len(i_vieux)} releves, "
      f"{100 * y[i_vieux].mean():.2f} % de canulars")
print(f"   test          : {len(i_recent)} releves, "
      f"{100 * y[i_recent].mean():.2f} % de canulars")
p_vieux = Pipeline([("prep", clone(socle12)), ("modele", foret())])
p_vieux.fit(df[COLS_FINALES].iloc[i_vieux], y[i_vieux])
pr = p_vieux.predict_proba(df[COLS_FINALES].iloc[i_recent])[:, 1]
mq = pr >= seuil_operationnel
v = int(((y[i_recent] == 1) & mq).sum())
rap_arch = 100 * v / max(int(y[i_recent].sum()), 1)
pre_arch = 100 * v / max(int(mq.sum()), 1)
print(f"   attrapes {rap_arch:.1f} | vrais {pre_arch:.1f}")
print(f"   (phase 8, coupure au quantile 75 % : attrapes "
      f"{JOURNAL[3][1]:.1f} | vrais {JOURNAL[3][2]:.1f})")

print("\n--- Ce qu'on surveille quand la verite n'arrive jamais ---")
ref = pipeline_final.predict_proba(df[COLS_FINALES].iloc[i_tr_t])[:, 1]
print(f"1. Taux d'alerte : part des releves au-dessus de la frontiere.")
print(f"   reference (apprentissage) : {100 * (ref >= seuil_operationnel).mean():.2f} %"
      f"  |  observe (test) : {100 * marque_test.mean():.2f} %")
print(f"2. Probabilite moyenne annoncee par le systeme.")
print(f"   reference : {ref.mean():.4f}  |  observe : {proba_test.mean():.4f}")
inconnues_ref = 100 * (~df["ville"].iloc[i_tr_t].isin(
    df["ville"].iloc[i_tr_t].value_counts()[lambda s: s >= 30].index)).mean()
inconnues_test = 100 * (~df["ville"].iloc[i_te_t].isin(
    df["ville"].iloc[i_tr_t].value_counts()[lambda s: s >= 30].index)).mean()
print(f"3. Part de villes jamais vues a l'apprentissage.")
print(f"   reference : {inconnues_ref:.1f} %  |  observe : {inconnues_test:.1f} %")
print(f"4. Part de champs vides (country, state, duree).")
for c in ["country", "state"]:
    a = 100 * df[f"{c}_absent"].iloc[i_tr_t].mean()
    b = 100 * df[f"{c}_absent"].iloc[i_te_t].mean()
    print(f"   {c:<10} reference : {a:.1f} %  |  observe : {b:.1f} %")
print("\nAucun de ces quatre indicateurs n'a besoin de savoir si le releve etait "
      "un canular.")
print("Frequence : releve chaque semaine, compare a la reference de "
      "l'apprentissage.")
print("Seuil d'alerte : on rappelle les analystes des qu'un indicateur "
      "s'ecarte de plus de 50 %\nde sa reference deux semaines de suite "
      "(ex. taux d'alerte qui passe de 5 % a 8 %).")


# ===========================================================================
# Recapitulatif : les deux nombres, phase apres phase
# ===========================================================================
print("\n" + "=" * 74)
print("LES DEUX NOMBRES, PHASE APRES PHASE")
print("=" * 74)
print(f"{'etape':<48}{'attrapes':>10}{'vrais':>9}")
print("-" * 74)
for etiquette, rappel, precision, _ in JOURNAL:
    print(f"{etiquette:<48}{rappel:>9.1f}{precision:>9.1f}")
print("-" * 74)
for etiquette, _, _, commentaire in JOURNAL:
    if commentaire:
        print(f"  {etiquette.split('.')[0]:>3}. {commentaire}")
print("\nFin de l'analyse.")


