# Rapport au Conseil — relevés Klaxo-3

> **⚠️ Khalil : tous les chiffres viennent de `analyse.py` et sont exacts.
> Les blocs ✍️ sont à écrire par toi, avec tes mots — le sujet demande
> explicitement que ce ne soit pas rédigé par une IA. Quelques phrases
> naturelles suffisent. Supprime ce bloc avant de rendre.**

---

# Partie 1-1 — Réception

## Phase 1 — Ouvrir la caisse

| | |
|---|---|
| Lignes contenues dans le fichier | **88 875** |
| Lignes chargées directement (11 champs) | **88 679** |
| Lignes traitées à part | **196** |
| Lignes finalement en mémoire | **88 875** (les 196 ont été réparées) |

**Ce qu'il y a dans les 196 lignes.** Elles portent 12 champs. En regardant le
comportement de chaque position sur les 196 lignes :

| Position | Ce qu'on y trouve | Conclusion |
|---|---|---|
| 4 | vide sur 196/196 | champ surnuméraire |
| 5 | un nombre sur 196/196 | `duration_seconds` |
| 6 | une forme (`light`, `oval`…) ou vide, 196/196 | `shape` |
| 7 | `"5 minutes"`, `"2 hours"`, `"30sec"` | `duration_hours_min` |
| 9 / 10 / 11 | date / nombre / nombre | `date_posted`, `latitude`, `longitude` |

Ces lignes ont donc **deux** défauts : un champ vide inséré en position 4, et
`shape` / `duration_seconds` écrites dans l'ordre inverse. Sur ces relevés,
`city` et `country` sont toujours vides et les coordonnées valent 0.

```
10/1/2006 12:00,,,,,0,,,"((EDITORIAL COMMENT ABOUT THE UFO PHENOMEN))  ufo+alien+reptiles",10/30/2006,0,0
```

> ✍️ **À écrire** : ce qui cloche dans cette ligne, et pourquoi tu as choisi de
> réparer ces 196 lignes plutôt que de les jeter.

## Phase 2 — Rien n'est du bon type

| # | Champ | Anomalie | Compte | Origine |
|---|---|---|---|---|
| 1 | `latitude` | `'33q.200088'` — un `q` dans le nombre | **1** | transmission |
| 2 | `duration_seconds` | backtick : `` 2` ``, `` 8` ``, `` 0.5` `` | **3** | témoin |
| 3 | `datetime` | heure `24:00`, qui n'existe pas | **1 262** | transmission |
| 4 | `latitude`/`longitude` | coordonnées exactement (0, 0) | **1 690** | capteur / géocodage |
| 5 | `duration_seconds` | durée max : 97 836 000 s = **3,1 ans** | 1 | témoin |

**La colonne cassée par une seule valeur** : `latitude`. Une valeur sur 88 875
suffit à faire lire toute la colonne comme du texte — d'où la carte impossible.
Les `24:00` sont relus comme minuit du lendemain (1 262 récupérés).

> ✍️ **À écrire** : pourquoi tu classes chaque anomalie côté témoin, capteur ou
> transmission.

## Phase 3 — Trier les canulars

**Règle** : un relevé est un canular si le Bureau a collé une marque `((HOAX))`
ou une note NUFORC contenant « hoax » dans le témoignage.

**783 relevés**, soit **0,88 %**.

Limites : **30** témoignages parlent de « hoax » hors annotation (c'est le
témoin qui dénonce) ; **589** marques sont des `((HOAX??))` avec deux points
d'interrogation, donc un soupçon et non une preuve ; un canular jamais repéré
par le Bureau reste étiqueté « pas canular ».

> ✍️ **À écrire** : la limite que tu retiens comme la plus gênante, et pourquoi.

## Phases 4, 5 et 6 — Premier verdict, contrôle de fuite, stagiaire

| La colonne | Qui écrit | À quel moment | Savait déjà s'il s'agissait d'un canular |
|---|---|---|---|
| `datetime` | le témoin | le soir de l'observation | non |
| `city` / `state` / `country` | le témoin | au signalement | non |
| `shape` | le témoin | au signalement | non |
| `duration_seconds` | le témoin | au signalement | non |
| `duration_hours_min` | le témoin | au signalement | non |
| `latitude` / `longitude` | le géocodage | au traitement automatique | non |
| `comments` | le témoin **puis un employé du Bureau** | le soir, puis des semaines plus tard | **OUI** |
| `date_posted` | le Bureau | à la publication, après lecture | **OUI** |
| dérivées de ces deux colonnes | — | après annotation | **OUI** |

| | Attrapés sur 100 | Vrais sur 100 signalés |
|---|---|---|
| Phase 4 — avec le témoignage | **69,4** | **95,8** |
| Phase 5 — sans les colonnes écrites après coup | **3,6** | **4,5** |

Phase 6 — le stagiaire (« jamais un canular ») : **99,12 %** de bonnes réponses,
**0** canular attrapé sur les 196 du jeu de test.

> ✍️ **À écrire (le passage le plus important)** : pourquoi le premier chiffre
> n'avait pas le droit d'exister. L'étiquette a été *extraite* de `comments` en
> phase 3 ; donner `comments` au modèle revient à lui montrer la réponse écrite
> dans la question. Et pourquoi le 99,12 % du stagiaire ne prouve rien.

---

# Partie 1-2 — Le Conseil renvoie le rapport

## Phase 7 — Plusieurs témoins, un seul événement

**Colonnes utilisées pour reconnaître un même événement : le jour
d'observation + la ville + l'état.**

| | |
|---|---|
| Événements distincts | 85 845 |
| Événements signalés par plus d'un témoin | **2 400** |
| Témoins du plus gros | **56** — Tinley Park (IL), 31 octobre 2004 |
| Relevés appartenant à un événement multi-témoins | 5 430 |
| Relevés à cheval sur les deux côtés dans la découpe d'hier | **2 380** |

Le plus gros événement est exactement celui que le conseiller à la cartographie
citait : Tinley Park, automne 2004. Le script affiche ses 56 témoins alignés,
tous du même côté de la nouvelle découpe.

**Témoignages recopiés mot pour mot** : **617 lignes** concernées, soit **364
lignes en trop**. Elles sont conservées, mais leur événement les maintient du
même côté de la découpe.

| Le même modèle (témoignage compris) | Attrapés | Vrais |
|---|---|---|
| Découpe aléatoire (hier) | 69,4 | 95,8 |
| Découpe par événement | **67,5** | **96,0** |

> ✍️ **À écrire** : ce que l'écart révèle. Piste : la baisse est réelle mais
> modeste, parce que la fuite par le témoignage (phase 5) était bien plus grosse
> que celle par les témoins d'un même événement. Les deux fuites existent, elles
> ne pèsent pas pareil.

## Phase 8 — L'ordre des choses

**Date choisie pour couper : `date_posted`.** C'est l'ordre dans lequel le
Bureau découvre les dossiers. Couper sur la date d'observation ferait entrer
dans l'apprentissage des dossiers publiés en 2014 (une observation de 1950
signalée récemment) : l'ordre de l'information ne serait pas respecté.

| | Relevés | Canulars |
|---|---|---|
| Avant la coupure (apprentissage) | 67 268 | **0,93 %** |
| Après la coupure (test) | 21 607 | **0,74 %** |

Date de coupure : **10 octobre 2011** (quantile 75 %).

**Les deux proportions ne sont pas égales, et voici pourquoi.** Taux de canulars
par année de publication :

| Année | 1998 | 2002 | 2004 | 2006 | 2008 | 2011 | 2013 |
|---|---|---|---|---|---|---|---|
| Canulars | 0,00 % | 0,00 % | 0,03 % | 1,04 % | **2,77 %** | 1,84 % | 0,62 % |

> ✍️ **À écrire (2 lignes, le Conseil y tient)** : l'étiquette ne mesure pas les
> canulars, elle mesure l'activité d'annotation du Bureau. Avant 2005 personne
> n'annotait `((HOAX))` : un canular de 1998 est étiqueté « pas canular » non
> pas parce qu'il n'en était pas un, mais parce qu'aucun employé ne l'a écrit.

Deux nombres après cette découpe : **3,8** attrapés, **3,1** vrais.

## Phase 9 — Les cases vides

| Colonne | Trou → canulars | Rempli → canulars |
|---|---|---|
| `country` (12 561 trous) | **1,21 %** | 0,83 % |
| `state` (7 519 trous) | **1,25 %** | 0,85 % |
| `duration_hours_min` (3 108 trous) | **2,28 %** | 0,83 % |

Un relevé dont la durée écrite à la main manque est presque **3 fois** plus
souvent un canular.

**Traitement retenu** : on bouche (médiane pour les nombres, catégorie
`inconnu` pour les textes) **et** on ajoute trois colonnes témoins
`country_absent`, `state_absent`, `duration_hours_min_absent`.

> ✍️ **À écrire** : en quoi ce traitement ne détruit pas ce qu'on vient de
> mesurer. Piste : boucher le trou rend la colonne utilisable, la colonne témoin
> garde l'information « il y avait un trou ici », qui est justement le signal.

Deux nombres : **1,9** attrapés, **2,0** vrais.

## Phase 10 — La chaîne de traitement

Tout ce qui s'apprend depuis les données (médiane, liste de catégories,
vocabulaire) est calculé **à l'intérieur du `Pipeline` scikit-learn**, donc sur
l'apprentissage seul. Aucun calcul appris ne précède la découpe dans
`analyse.py`.

| | Canulars |
|---|---|
| Partie apprentissage | 0,93 % (624 sur 67 268) |
| Partie test | 0,74 % (159 sur 21 607) |

**Démonstration sur un relevé neuf** (inventé à la main, un seul appel) :
triangle, Tinley Park, 23 h, 300 secondes → le système répond *pas un canular*,
probabilité 0,010.

## Phase 11 — Combien de temps ça a duré

| | |
|---|---|
| Durée utilisable via la colonne en secondes seule | 81 650 |
| Durées **récupérées** grâce à la colonne écrite à la main | **114** |
| Relevés dont la durée reste inutilisable | **7 111** |
| Relevés où les deux colonnes se contredisent (facteur > 2) | **1 175** |
| Durée médiane | **180 s** (3 minutes) |
| Relevés annonçant plus d'une journée | **201** |

Exemple de contradiction : la colonne en secondes annonce **20 s** alors que le
témoin avait écrit **« 1/2 hour »**.

Les trois durées les plus longues : 97 836 000 s (`31 years`), 82 800 000 s
(`23000hrs`), 66 276 000 s (`21 years`).

**Décision** : ce ne sont pas des observations continues mais des périodes de
vie. Elles sont plafonnées à 24 h, avec une colonne témoin `duree_aberrante`
(201 relevés). Aucune ligne n'a disparu. La médiane reste 180 s avant comme
après — elle est robuste ; c'est la moyenne qui aurait sauté.

Deux natures d'aberration nommées : les durées **absentes ou nulles** (7 111) et
les durées **impossibles** (201 relevés au-delà de 24 h).

> ✍️ **À écrire** : pourquoi tu plafonnes plutôt que de supprimer ces lignes.

## Phase 12 — La ville et l'heure

| | |
|---|---|
| Villes distinctes | **22 018** |
| Villes n'apparaissant qu'une seule fois | **14 177** |
| Largeur du tableau — une colonne par ville | **22 070 colonnes** |
| Largeur du tableau — après regroupement | **330 colonnes** |

**Règle appliquée aux villes** : une ville n'a sa colonne que si elle apparaît
au moins 30 fois dans la partie apprentissage ; toutes les autres tombent dans
une catégorie commune. Le seuil est appris sur l'apprentissage seul, jamais sur
le fichier entier.

**L'heure** est encodée sur un cercle (sinus + cosinus) :

| Distance | Valeur |
|---|---|
| entre 23 h et 0 h | **0,2611** |
| entre 23 h et 20 h | **0,7654** |

23 h est donc bien **2,9 fois plus proche** de minuit que de 20 h.

**Les formes** : **29** au départ, **28** après fusion des deux paires
orthographiques (`round` → `circle`, `changed` → `changing`) ; les formes vues
moins de 30 fois sont regroupées avec les rares.

Deux nombres : **7,5** attrapés, **1,3** vrais.

---

# Partie 1-3 — Défendre une décision

## Phase 13 — La facture du Bureau

Grille votée par le Conseil : **30 crédits** par canular laissé passer,
**2 crédits** par relevé honnête marqué à tort.

| Frontière | Canulars ratés | Fausses alertes | Facture |
|---:|---:|---:|---:|
| 0,01 | 70 | 9 213 | 20 526 |
| 0,02 | 98 | 5 608 | 14 156 |
| 0,05 | 130 | 2 169 | 8 238 |
| 0,10 | 147 | 853 | 6 116 |
| 0,20 | 157 | 266 | 5 242 |
| **0,50** (défaut) | 158 | 27 | **4 794** |
| **0,8105** (retenue) | 158 | 3 | **4 746** |

| | Crédits |
|---|---:|
| Facture à la frontière par défaut (0,5) | 4 794 |
| Facture à la frontière retenue (0,8105) | **4 746** |
| **Écart** | **48** |
| Référence : ne rien signaler du tout (159 × 30) | 4 770 |
| Gain réel face au système qui ne fait rien | **24 crédits, soit 0,5 %** |

**Le calcul qui explique tout** : pour qu'un signalement soit rentable, un
canular attrapé doit coûter moins de 15 fausses alertes — c'est-à-dire une
précision supérieure à **1/16 = 6,25 %**. Le modèle ne dépasse ce seuil que
tout en haut de ses probabilités, là où il ne signale qu'une poignée de
relevés. Abaisser la frontière à 0,02 attrape 61 canulars de plus mais génère
5 608 fausses alertes : la facture triple.

**Frontière opérationnelle** : le Bureau accepte de relire 5 % des relevés,
soit une frontière à **0,0850** → 17 canulars attrapés, 1 117 fausses alertes,
6 494 crédits. Ce n'est pas l'optimum économique mais un budget d'analystes ;
c'est elle qui sert aux phases 15 à 17, la frontière la moins chère ne
signalant presque rien.

> ✍️ **À écrire** : ta décision, en crédits. Le point à défendre : l'optimum
> économique est presque le système du stagiaire (phase 6), et cette fois tu
> peux le prouver avec des crédits au lieu de l'affirmer.

## Phase 14 — Une promesse à 80 %

**Avant correction** (forêt brute, 8 tranches d'effectif égal) :

| Tranche | Relevés | Annoncé | Observé |
|---|---:|---:|---:|
| 4 | 2 701 | 0,47 % | 0,70 % |
| 5 | 2 700 | 0,73 % | 0,56 % |
| 6 | 2 701 | 1,39 % | 0,81 % |
| 7 | 2 701 | 2,73 % | 0,93 % |
| 8 | 2 701 | **10,39 %** | **1,26 %** |

**Sens de l'erreur : le système est TROP CONFIANT.** Sur les relevés où il
annonce 10,39 % de chances de canular, il n'y en a réellement que 1,26 % —
huit fois moins. Biais moyen : **+0,0123**.

**Après correction** (calibration isotonique apprise sur une part de
l'apprentissage jamais utilisée pour ajuster les arbres) : biais moyen
**+0,0005**, et la tranche haute annonce 1,24 % pour 1,22 % observé.

> ✍️ **À écrire** : la réponse à la conseillère. Elle demandait si « environ
> 80 % » veut dire 80 % — la réponse est non, et voilà de combien.

## Phase 15 — Deux analystes, deux chiffres

| | |
|---|---|
| Taille de la partie test | 21 607 relevés |
| **Canulars réellement présents dedans** | **159** |
| Nombre de découpes utilisées | **10** |

| Mesure | Moyenne | Fourchette |
|---|---:|---|
| Canulars attrapés sur 100 | 10,5 | **[7,1 ; 14,6]** |
| Vrais canulars sur 100 signalés | 1,7 | [1,1 ; 2,3] |
| Précision moyenne | 1,32 | [0,98 ; 1,45] — taux de base 0,88 |

**Réponse au Conseil sur les deux analystes** : l'écart entre 0,31 et 0,34
(3 points) est plus petit que l'amplitude de nos propres fourchettes
(**7,5 points** sur le rappel). Les deux analystes ont mesuré la même chose ;
la question « lequel déployer » n'a pas de réponse chiffrable.

> ✍️ **À écrire** : pourquoi 159 canulars suffisent à expliquer une fourchette
> aussi large.

## Phase 16 — Trois dossiers sur le bureau

| Dossier | Relevé | Probabilité | Vrai état |
|---|---|---:|---|
| 1. forte confiance | n° 28558 — Phoenix (us), forme `unknown`, 23 h, durée inconnue | 1,0000 | **pas un canular** |
| 2. tout juste au-dessus | n° 1071 — White Lake (us), `unknown`, 22 h, 900 s | 0,0850 | pas un canular |
| 3. canular laissé passer | n° 5049 — Vacaville (us), `triangle`, 22 h, 120 s | 0,0800 | **CANULAR** |

Explication de dossier (on neutralise une colonne à la fois et on regarde de
combien la probabilité bouge **pour ce relevé**) :

- **Dossier 1** : `heure` (+1,0000), `shape_propre` (+0,9750), `ville` (+0,7450) — tout pousse dans le même sens, et pourtant le modèle se trompe.
- **Dossier 2** : `duree` **retient** (−0,4300) pendant que forme et heure poussent : le relevé bascule de justesse.
- **Dossier 3** : le canular raté est à 0,0800 pour une frontière à 0,0850 — il manque **0,005**.

**L'ensemble** (permutation, chute de la précision moyenne) :

| Colonne | Effet |
|---|---:|
| `duration_hours_min_absent` | **+0,00233** |
| `country` | +0,00190 |
| `latitude` | +0,00170 |
| `state_absent` | +0,00167 |
| `country_absent` | +0,00120 |
| `duree` | +0,00084 |
| `shape_propre` | +0,00062 |
| `longitude` | +0,00055 |
| `duree_aberrante` | −0,00001 |
| `ville` | −0,00090 |
| `heure` | −0,00108 |

> ✍️ **À écrire — la colonne dont la place surprend.** Piste : la colonne la
> plus utile du modèle n'est pas une observation, c'est **l'absence** d'une
> observation (`duration_hours_min_absent`). Ce que le témoin n'a pas écrit
> compte plus que ce qu'il a écrit. À l'inverse `ville` et `heure`, sur
> lesquelles on a passé toute la phase 12, ont un effet négatif — elles
> n'apportent rien.

## Phase 17 — L'angle mort du Bureau

Part des États-Unis dans la transmission : **79,1 %**.

| Zone | Relevés | Canulars | % canulars | Attrapés | Vrais |
|---|---:|---:|---:|---:|---:|
| États-Unis | 18 165 | 116 | 0,64 % | 8,6 | 1,1 |
| inconnu / autre | 2 444 | 23 | 0,94 % | 17,4 | 2,0 |
| Canada | 677 | 8 | 1,18 % | 12,5 | 5,0 |
| Royaume-Uni | 215 | 8 | **3,72 %** | 25,0 | 8,7 |
| Australie | 83 | 2 | 2,41 % | 0,0 | 0,0 |
| Allemagne | 23 | 2 | **8,70 %** | 0,0 | 0,0 |
| **GLOBAL** | 21 607 | 159 | 0,74 % | 10,7 | 1,5 |

La proportion de canulars n'est pas la même partout : de 0,64 % aux États-Unis
à 3,72 % au Royaume-Uni. Le chiffre global est écrasé par la zone américaine,
qui pèse 84 % du jeu de test.

**Décision : une seule frontière pour toutes les zones.** Les zones hors
États-Unis pèsent au mieux quelques dizaines de canulars — l'Allemagne en a
**2**. La phase 15 a montré qu'avec 159 canulars la fourchette fait déjà
7,5 points ; avec 2 canulars, aucun réglage par zone n'est mesurable.

> ✍️ **À écrire** : ta décision en trois lignes, et pourquoi ne pas régler par
> zone n'est pas de la paresse.

## Phase 18 — La transmission d'archive

Proportion de canulars par année de publication :

| Année | 1998 | 2001 | 2004 | 2005 | 2006 | 2007 | **2008** | 2010 | 2012 | 2014 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| % canulars | 0,00 | 0,03 | 0,03 | 0,43 | 1,04 | 1,91 | **2,77** | 1,54 | 0,48 | 1,68 |

**La courbe n'est pas plate.** Trois époques : un Bureau qui n'annote jamais
(1998-2004), un Bureau qui annote massivement (2005-2011), puis un
relâchement (2012-2013). Rien dans le fichier ne signale ces trois régimes.

**L'épreuve ancien → récent** (coupure à 2007-10-08, à la médiane) :

| | Relevés | % canulars | Attrapés | Vrais |
|---|---:|---:|---:|---:|
| Apprentissage (ancien) | 44 627 | 0,37 % | — | — |
| Test (récent) | 44 248 | 1,40 % | **2,9** | **2,1** |
| Rappel phase 8 (quantile 75 %) | 21 607 | 0,74 % | 3,8 | 3,1 |

Le modèle apprend sur une époque où le Bureau annotait quatre fois moins, puis
on le juge sur une époque où il annotait beaucoup : les deux nombres baissent.

**Ce qu'on surveille quand la vérité n'arrive jamais** — quatre indicateurs,
aucun n'a besoin de connaître l'étiquette :

| Indicateur | Référence (apprentissage) | Observé (test) |
|---|---:|---:|
| 1. Taux d'alerte (part au-dessus de la frontière) | 3,77 % | 5,25 % |
| 2. Probabilité moyenne annoncée | 0,0225 | 0,0196 |
| 3. Part de villes jamais vues à l'apprentissage | 70,2 % | 71,4 % |
| 4. Part de `country` vide | 15,0 % | 11,3 % |

**Fréquence** : relevé chaque semaine, comparé à la référence de
l'apprentissage.
**Seuil de rappel des analystes** : dès qu'un indicateur s'écarte de plus de
50 % de sa référence deux semaines de suite (par exemple un taux d'alerte qui
passe de 3,8 % à 5,7 %).

> ✍️ **À écrire** : pourquoi surveiller le taux d'alerte plutôt que le rappel,
> et ce que tu ferais si l'indicateur 3 (villes inconnues) montait d'un coup.

---

## Les deux nombres, phase après phase

| Étape | Attrapés sur 100 | Vrais sur 100 signalés | Ce qui a changé |
|---|---|---|---|
| 4. découpe aléatoire, témoignage compris | 69,4 | 95,8 | l'étiquette est extraite du témoignage |
| 7. découpe par événement | 67,5 | 96,0 | les témoins d'un même événement restent du même côté |
| 5. sans les colonnes écrites après coup | 3,6 | 4,5 | on retire la fuite : le vrai niveau apparaît |
| 8. découpe dans l'ordre du temps | 3,8 | 3,1 | le passé ne lit plus l'avenir |
| 9. la trace des trous est gardée | 1,9 | 2,0 | boucher un trou ≠ effacer sa trace |
| 12. ville regroupée + heure cyclique | 7,5 | 1,3 | un tableau large ne vaut pas un tableau utile |

**Un point d'honnêteté à ne pas cacher au Conseil** : sur le jeu de test, la
précision moyenne du modèle final tourne autour de **1,2 %** pour un taux de
base de **0,74 %**. Le modèle n'est donc que très légèrement meilleur que le
hasard.

> ✍️ **À écrire (la conclusion du rapport)** : ce que ça veut dire. Piste
> défendable : une fois toutes les triches retirées, il ne reste presque rien —
> et c'est logique au vu de la phase 8. L'étiquette n'est pas une propriété du
> relevé, c'est la trace d'un employé du Bureau qui, des années plus tard, a
> décidé d'écrire `((HOAX))`. La forme, la durée et la ville d'une observation
> ne peuvent pas prédire ce geste-là. Le vrai livrable de ces six phases n'est
> donc pas un bon score : c'est la démonstration que le score de départ était
> faux.

> ✍️ **À écrire aussi** : ce que tu proposerais au Conseil pour la suite (par
> exemple : refaire la phase 3 avec une étiquette qui ne vienne pas du
> témoignage annoté, ou restreindre l'analyse aux années où le Bureau annotait
> vraiment).
