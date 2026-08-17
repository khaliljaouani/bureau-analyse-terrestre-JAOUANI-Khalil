# Rapport au Conseil — réception des relevés Klaxo-3

> **⚠️ Khalil : les chiffres ci-dessous sortent de `analyse.py` et sont exacts.
> Les blocs marqués ✍️ sont à écrire par toi, avec tes mots (le sujet demande
> explicitement que ce ne soit pas rédigé par une IA). Quelques phrases
> naturelles suffisent. Supprime ce bloc d'avertissement avant de rendre.**

---

## Phase 1 — Ouvrir la caisse

| | |
|---|---|
| Lignes contenues dans le fichier | **88 875** |
| Lignes chargées directement (11 champs) | **88 679** |
| Lignes qu'il a fallu traiter à part | **196** |
| Lignes finalement en mémoire | **88 875** (196 réparées et réinjectées) |

Aucune ligne n'a été perdue : 88 679 + 196 = 88 875.

**Ce qu'il y a dans les 196 lignes mises à part.** Elles portent 12 champs au
lieu de 11. En regardant le comportement de chaque position sur les 196 lignes :

| Position | Ce qu'on y trouve | Conclusion |
|---|---|---|
| 4 | vide sur 196/196 | champ surnuméraire |
| 5 | un nombre sur 196/196 | `duration_seconds` |
| 6 | une forme (`light`, `oval`…) ou vide, 196/196 | `shape` |
| 7 | `"5 minutes"`, `"2 hours"`, `"30sec"` | `duration_hours_min` |
| 9 / 10 / 11 | date / nombre / nombre | `date_posted`, `latitude`, `longitude` |

Ces lignes ont donc **deux** défauts : un champ vide inséré en position 4, et
les colonnes `shape` et `duration_seconds` écrites dans l'ordre inverse.
Sur ces 196 relevés, `city`, `country` sont toujours vides et
latitude/longitude valent toujours 0.

Exemple de ligne problématique (ligne 877 du fichier) :

```
10/1/2006 12:00,,,,,0,,,"((EDITORIAL COMMENT ABOUT THE UFO PHENOMEN))  ufo+alien+reptiles",10/30/2006,0,0
```

> ✍️ **À écrire (3-4 phrases)** : ce qui cloche dans cette ligne, et pourquoi tu
> as choisi de réparer ces 196 lignes plutôt que de les jeter. Points que tu
> peux utiliser : le lecteur CSV standard s'arrête net sur ces lignes ; en les
> jetant on perdrait 196 observations réelles ; le remapping est vérifiable
> puisque chaque position a un comportement constant sur les 196 lignes.

---

## Phase 2 — Rien n'est du bon type

Conversions effectuées : `latitude`, `longitude`, `duration_seconds` en
nombres ; `datetime` et `date_posted` en dates. **Aucune ligne supprimée.**

| # | Champ | Anomalie | Compte exact | Origine |
|---|---|---|---|---|
| 1 | `latitude` | `'33q.200088'` — un `q` au milieu du nombre | **1** | service de transmission |
| 2 | `duration_seconds` | backtick collé au nombre : `` 2` ``, `` 8` ``, `` 0.5` `` | **3** | témoin (faute de frappe) |
| 3 | `datetime` | heure `24:00`, qui n'existe pas | **1 262** | service de transmission |
| 4 | `latitude`/`longitude` | coordonnées exactement (0, 0) | **1 690** | capteur / géocodage |
| 5 | `duration_seconds` | durées impossibles : 0 seconde | **7 223** | témoin |
| 6 | `duration_seconds` | durée maximale : 97 836 000 s = **3,1 ans** d'observation continue | 1 | témoin |

Champs vides après typage : `country` 12 561 (14,1 %), `state` 7 519 (8,5 %),
`duration_hours_min` 3 108 (3,5 %), `shape` 3 006 (3,4 %), `city` 196,
`comments` 35, `latitude` 1.

**La colonne rendue inutilisable par une seule valeur** : `latitude`. Sur
88 875 valeurs, la seule `'33q.200088'` suffit à faire lire toute la colonne
comme du texte — d'où l'impossibilité de tracer la carte.

Traitements retenus : le `q` et les backticks sont mis à `NaN` (valeur
irrécupérable), les `24:00` sont relus comme minuit du lendemain (1 262
récupérées).

> ✍️ **À écrire (4-5 phrases)** : pourquoi tu classes chaque anomalie du côté
> du témoin, du capteur ou de la transmission. Le raisonnement attendu : un
> backtick est une glissade de doigt (touche voisine du 1) donc c'est humain ;
> (0,0) est un point en plein golfe de Guinée, donc c'est le géocodage qui a
> échoué, pas un lieu ; `24:00` est une convention d'écriture systématique,
> donc c'est la chaîne de transmission.

---

## Phase 3 — Trier les canulars

**La règle, en une phrase** : un relevé est un canular si le Bureau a lui-même
collé une marque `((HOAX))` ou une note NUFORC contenant « hoax » dans le
témoignage.

| | |
|---|---|
| Relevés marqués canulars | **783** |
| Proportion | **0,88 %** (783 sur 88 875) |

**Ce que la règle rate ou attrape à tort :**

- **30** témoignages parlent de « hoax » en dehors des annotations du Bureau —
  c'est le témoin lui-même qui dénonce un canular, la règle les ignore.
- **589** marques sont écrites `((HOAX??))` avec deux points d'interrogation :
  c'est un soupçon d'analyste, pas une preuve établie.
- Un canular que le Bureau n'a jamais repéré reste étiqueté « pas canular » :
  on n'apprend donc pas à détecter les canulars, on apprend à imiter le Bureau.

> ✍️ **À écrire (2-3 phrases)** : la limite que tu retiens comme la plus
> gênante, et pourquoi.

---

## Phase 4 — Le premier verdict

Modèle : forêt aléatoire (200 arbres), 3 044 colonnes, **témoignage compris**
(TF-IDF sur `comments`, 3 000 mots).

Découpage : 66 656 relevés d'apprentissage / **22 219 relevés de test jamais
vus pendant l'apprentissage** (tirage stratifié, graine 42). Les deux nombres
ci-dessous sont calculés **uniquement sur ces 22 219 relevés de test**.

| Question du Conseil | Réponse |
|---|---|
| Sur 100 canulars réellement présents, combien le système en attrape | **51,0** |
| Sur 100 relevés que le système signale, combien en sont vraiment | **100,0** |

---

## Phase 5 — Le Conseil ne vous croit pas

| La colonne | Qui écrit cette information | À quel moment | Savait déjà s'il s'agissait d'un canular |
|---|---|---|---|
| `datetime` | le témoin | le soir de l'observation | non |
| `city` / `state` | le témoin | au signalement | non |
| `country` | le témoin | au signalement | non |
| `shape` | le témoin | au signalement | non |
| `duration_seconds` | le témoin | au signalement | non |
| `duration_hours_min` | le témoin | au signalement | non |
| `latitude` / `longitude` | le géocodage (capteur) | au traitement automatique | non |
| `comments` | le témoin **puis un employé du Bureau** | le soir, puis des semaines plus tard | **OUI** |
| `date_posted` | le Bureau | à la publication, après lecture | **OUI** |
| `longueur_temoignage` | dérivée de `comments` | après annotation | **OUI** |
| `delai_publication` | dérivée de `date_posted` | après traitement | **OUI** |

Les quatre colonnes qui répondent OUI sortent du modèle. Modèle honnête :
42 colonnes, aucune écrite après coup.

| | Avant (phase 4) | Après (phase 5) |
|---|---|---|
| Canulars attrapés sur 100 | 51,0 | **1,0** |
| Vrais canulars sur 100 signalés | 100,0 | **22,2** |

> ✍️ **À écrire — c'est le passage le plus important du rapport (3 lignes)** :
> pourquoi le premier chiffre n'avait pas le droit d'exister. Le prof précise
> que « le modèle est devenu moins bon » n'explique rien. La chaîne à
> expliquer avec tes mots : l'étiquette « canular » a été **extraite** de
> `comments` en phase 3 ; `comments` contient l'annotation `((HOAX))` écrite
> par l'employé du Bureau ; donner `comments` au modèle revient donc à lui
> montrer la réponse déjà écrite dans la question. Une précision de 100 %
> n'est pas une performance, c'est la signature d'une recopie. Et devant un
> signalement qui arrive à l'instant, cette annotation n'existe pas encore :
> le modèle de la phase 4 est inutilisable en vrai.

---

## Phase 6 — Le modèle le plus bête du Bureau

Système du stagiaire : répondre « ce n'est pas un canular », toujours.

| | Taux de bonnes réponses | Canulars attrapés sur 100 |
|---|---|---|
| Stagiaire | **99,12 %** | **0,0** |
| Vrai modèle (phase 5) | 99,10 % | 1,0 |

Sur les **196 canulars** présents dans le jeu de test, le stagiaire en rate
**196**. Son taux de bonnes réponses est même **légèrement supérieur** à celui
du vrai modèle.

**Mesure présentée au Conseil** : le rappel — le nombre de canulars réellement
attrapés — et non le taux de bonnes réponses.

> ✍️ **À écrire (3 lignes, à défendre)** : pourquoi le 99,12 % du stagiaire ne
> prouve strictement rien. Matière : les canulars représentent 0,88 % des
> relevés, donc répondre « jamais » est juste 99,12 % du temps sans rien
> apprendre ; le Bureau demande un système pour **trier les canulars**, or
> celui-ci n'en signale aucun ; une mesure qui donne un bon score à un système
> qui ne fait rien est une mauvaise mesure pour ce problème.

---

## Ce que je retiens

> ✍️ **À écrire (quelques phrases libres)** : par exemple, ce qui t'a le plus
> surpris entre la phase 4 et la phase 5, et ce que tu ferais différemment si
> tu devais fabriquer une meilleure étiquette de canular en phase 3.
