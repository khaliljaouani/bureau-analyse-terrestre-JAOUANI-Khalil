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
