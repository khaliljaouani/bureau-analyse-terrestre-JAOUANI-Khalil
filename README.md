# Bureau d'Analyse Terrestre — réception des relevés (Klaxo-3)

Analyse des 88 875 relevés d'apparitions transmis par la sonde Klaxo-3.

## Lancer

```bash
pip install pandas numpy scikit-learn scipy
python analyse.py
```

Le script télécharge la transmission tout seul et enchaîne les 6 phases
jusqu'au dernier chiffre. Le CSV (15 Mo) n'est pas dans le dépôt.

## Contenu

- `analyse.py` — le script complet, du téléchargement au verdict final
- `RAPPORT.md` — ce que lit le Conseil : les chiffres et les décisions
