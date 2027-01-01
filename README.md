# ERO1 — Optimisation du déneigement hivernal

## Présentation

ERO1 est un projet d'optimisation des opérations de déneigement urbain. Son objectif est de générer des itinéraires de déneigement efficaces à partir du réseau routier d'une ville, tout en prenant en compte :

- La distance totale parcourue par les déneigeuses.
- La priorité des rues à déneiger.
- Le coût opérationnel des tournées.
- La répartition des itinéraires entre plusieurs véhicules.
- La localisation des dépôts de déneigement.

Le projet utilise des graphes routiers issus d'OpenStreetMap et des algorithmes de théorie des graphes pour construire et optimiser les tournées.

---

## Structure du projet

```text
.
├── launch.sh
├── README.md
├── requirements.txt
├── data/
│   ├── depots_deneigement_saison_2025-2026.csv
│   ├── DONN_C9ES_20DU_20RECENSEMENT_20DE_202021_AGGLOM_C9RATION_20DE_20MONTR_C9AL_TOTAUX_20ET_20POURCENTAGES_0.XLSX
│   ├── en_1991-2020_Normals_QC_MONTREAL_TRUDEAU_(AIRPORT).csv
│   └── geobase.csv
├── latex/
│   ├── projet_ero1_v2.pdf
│   └── projet_ero1_v2.tex
└── src/
    ├── argument_parser.py
    ├── depot.py
    ├── enrich_graph.py
    ├── eulerize.py
    ├── main.py
    ├── solver.py
    └── utils/
        ├── cycles.py
        ├── districts.py
        ├── logger.py
        ├── plotter.py
        └── pretty_print.py
```

### Organisation du code

| Fichier | Responsabilité |
|---|---|
| `main.py` | Point d'entrée et orchestration du solveur. |
| `argument_parser.py` | Lecture et validation des paramètres d'optimisation. |
| `enrich_graph.py` | Calcul des priorités des rues selon leur proximité avec les points d'intérêt. |
| `eulerize.py` | Transformation du graphe routier en graphe eulérien. |
| `solver.py` | Découpage et regroupement des tournées, optimisation des points de départ. |
| `depot.py` | Ancrage des tournées aux dépôts de déneigement. |
| `utils/cycles.py` | Calcul des distances, durées, coûts et scores de priorité. |
| `utils/districts.py` | Lecture des secteurs et conversion des coordonnées des dépôts en nœuds du graphe. |
| `utils/plotter.py` | Génération des visualisations des graphes et des tournées. |
| `utils/logger.py` | Configuration des journaux d'exécution. |
| `utils/pretty_print.py` | Affichage structuré des données. |

---

## Installation

### Prérequis

- Python 3.10 ou supérieur.
- pip.
- Une connexion Internet pour récupérer les données OpenStreetMap.

### Environnement virtuel

Depuis la racine du projet :

```bash
python -m venv venv
```

Activation :

**Linux / macOS :**

```bash
source venv/bin/activate
```

**Windows :**

```bash
venv\Scripts\activate
```

Installation des dépendances :

```bash
pip install -r requirements.txt
```

---

## Configuration

Le projet utilise un fichier `.env` placé à la racine du dépôt.

Ce fichier contient les paramètres géographiques et économiques nécessaires au fonctionnement du solveur.

### Variables d'environnement

| Variable | Description |
|---|---|
| `CITY` | Ville dans laquelle effectuer l'optimisation. |
| `DISTRICTS` | Liste des secteurs à traiter. |
| `DISPLAY_OR_SAVE` | Choix entre affichage interactif et sauvegarde des graphes. |
| `SP_SPEED` | Vitesse moyenne des déneigeuses, en km/h. |
| `SP_COST_DAILY` | Coût fixe journalier d'une déneigeuse. |
| `SP_COST_PER_KM` | Coût opérationnel par kilomètre. |
| `SP_HOUR_THRESHOLD` | Nombre d'heures avant application du tarif supplémentaire. |
| `SP_COST_HOUR` | Coût horaire normal. |
| `SP_COST_OVERHOUR` | Coût horaire supplémentaire. |

### Exemple de configuration

```dotenv
CITY="Montreal, Quebec, Canada"

DISTRICTS="Outremont|Plateau-Mont-Royal"

DISPLAY_OR_SAVE="SAVE"

SP_SPEED=10
SP_COST_DAILY=500
SP_COST_PER_KM=1.1
SP_HOUR_THRESHOLD=8
SP_COST_HOUR=1.1
SP_COST_OVERHOUR=1.3
```

Les valeurs économiques ci-dessus correspondent aux hypothèses présentées dans les notes du projet. Elles peuvent être adaptées.

### Configuration des secteurs et des dépôts

La variable `DISTRICTS` accepte plusieurs secteurs séparés par `|`.

Deux formats sont possibles :

**Sans dépôt :**

```dotenv
DISTRICTS="Outremont|Plateau-Mont-Royal"
```

Dans ce cas, le solveur détermine automatiquement les points de départ des tournées à l'aide d'une heuristique.

**Avec dépôt :**

```dotenv
DISTRICTS="Outremont:(45.52,-73.61)|Plateau-Mont-Royal:(45.52,-73.57)"
```

Les coordonnées sont exprimées en latitude et longitude (WGS84).

Le solveur associe chaque dépôt au nœud routier le plus proche, puis construit des tournées qui commencent et se terminent à ce dépôt.

---

## Lancement

### Avec le script de lancement

Depuis la racine du projet :

```bash
./launch.sh
```

Le script propose différents scénarios d'optimisation ou un mode manuel permettant de définir les poids des critères.

### Lancement direct

Il est également possible de lancer le solveur directement :

```bash
python src/main.py
```

Les paramètres d'optimisation peuvent être fournis en arguments :

```bash
python src/main.py -fD 0.3 -fW 0.5 -fp 0.2
```

Pour afficher l'aide :

```bash
python src/main.py --help
```

### Paramètres d'optimisation

Trois coefficients permettent de définir l'importance relative des critères :

| Paramètre | Signification |
|---|---|
| `fD` | Importance de la distance parcourue. |
| `fW` | Importance de la priorité des rues. |
| `fp` | Importance du coût opérationnel. |

Les coefficients doivent respecter les contraintes suivantes :

\[
0 \leq f_D,f_W,f_p \leq 1
\]

\[
f_D+f_W+f_p=1
\]

Valeurs utilisées par défaut :

```text
fD = 0.3
fW = 0.5
fp = 0.2
```

Le solveur minimise une fonction heuristique combinant ces trois critères.

---

## Fonctionnement de l'algorithme

Pour chaque secteur, le programme exécute les étapes suivantes.

### 1. Récupération du réseau routier

Le réseau routier est récupéré depuis OpenStreetMap à l'aide d'OSMnx.

Seules les voies accessibles aux véhicules sont sélectionnées.

Le graphe est ensuite projeté dans un système de coordonnées métrique afin de faciliter les calculs géométriques.

### 2. Enrichissement du graphe

Les rues reçoivent un score de priorité compris entre 0 et 1.

Ce score dépend de leur proximité avec certains points d'intérêt :

- Écoles.
- Cabinets médicaux.
- Dentistes.
- Entrées de métro.

Les distances aux points d'intérêt sont calculées avec un algorithme de plus courts chemins multi-sources (Dijkstra).

La priorité est ensuite calculée selon une décroissance exponentielle :

\[
P(e)=e^{-\frac{d(e)}{L}}
\]

Où :

- \(d(e)\) représente la distance au point d'intérêt le plus proche.
- \(L\) représente un paramètre d'échelle dépendant des caractéristiques du graphe.

Les rues proches des points d'intérêt reçoivent ainsi une priorité plus élevée.

### 3. Eulérisation du graphe

Le graphe routier est transformé afin de permettre la construction d'un parcours eulérien.

Les déséquilibres entre degrés entrants et sortants sont identifiés.

Des arêtes virtuelles sont ajoutées pour rétablir l'équilibre, en utilisant des chemins routiers lorsque cela est possible.

### 4. Construction du circuit eulérien

Un circuit eulérien est calculé sur le graphe transformé.

Ce circuit permet de parcourir les arêtes du graphe eulérisé.

### 5. Découpage en sous-tournées

Le circuit eulérien est décomposé en plusieurs sous-cycles.

Une première séparation gloutonne est effectuée, puis les cycles sont regroupés afin d'obtenir un nombre plus réduit de tournées.

Les connexions entre les cycles sont calculées à l'aide de plus courts chemins.

### 6. Optimisation des points de départ

Deux stratégies sont disponibles :

- **Avec dépôt :** chaque sous-tournée est ancrée au dépôt correspondant. Si nécessaire, des chemins supplémentaires sont ajoutés pour relier le dépôt à la tournée et assurer le retour.
- **Sans dépôt :** une heuristique évalue les rotations possibles de chaque cycle et sélectionne le meilleur point de départ.

### 7. Calcul des indicateurs

Pour chaque sous-tournée, plusieurs indicateurs sont calculés :

- Distance totale.
- Durée estimée.
- Score de priorité.
- Coût opérationnel estimé.

Des statistiques sont également affichées dans les logs :

- Moyenne.
- Écart-type.
- Quartiles.
- Minimum et maximum.

### 8. Reconstruction des itinéraires

Les arêtes virtuelles introduites pendant l'eulérisation sont remplacées par leurs chemins routiers d'origine.

Les tournées finales sont ainsi représentées sous forme de séquences de nœuds routiers réels.

### 9. Visualisation

Les itinéraires sont exportés sous forme de cartes interactives.

---

## Visualisation et résultats

Les résultats sont enregistrés dans le dossier `output/`.

### Organisation des sorties

```text
output/
├── Outremont/
│   ├── map.html
│   ├── step2.png
│   └── step3.png
└── Plateau-Mont-Royal/
    ├── map.html
    ├── step2.png
    └── step3.png
```

### Cartes interactives

Le fichier `map.html` permet de visualiser les tournées dans un navigateur.

Les fonctionnalités disponibles comprennent :

- Affichage du réseau routier.
- Affichage individuel des sous-tournées.
- Activation et désactivation des différentes tournées.
- Sélection simultanée de toutes les tournées.
- Affichage des numéros d'étape en mode Debug.
- Identification des nœuds et des passages successifs.

Le programme ouvre automatiquement la carte dans le navigateur via un serveur HTTP local sur le port 8000.

### Images des graphes

Deux visualisations intermédiaires peuvent être générées :

| Fichier | Description |
|---|---|
| `step2.png` | Graphe routier enrichi avec les scores de priorité. |
| `step3.png` | Graphe après eulérisation. |

Le paramètre `DISPLAY_OR_SAVE` détermine si ces graphes sont affichés interactivement ou enregistrés sous forme d'images.

---

## Données

Le dossier `data/` contient les jeux de données de référence utilisés dans le cadre du projet :

| Fichier | Contenu |
|---|---|
| `depots_deneigement_saison_2025-2026.csv` | Données relatives aux dépôts de déneigement. |
| `DONN_C9ES_...XLSX` | Données du recensement de l'agglomération de Montréal. |
| `en_1991-2020_Normals_QC_MONTREAL_TRUDEAU_(AIRPORT).csv` | Normales climatiques de Montréal-Trudeau (1991-2020). |
| `geobase.csv` | Données géographiques de référence. |

Le réseau routier et les points d'intérêt utilisés pendant l'exécution sont récupérés directement depuis OpenStreetMap.

---

## Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Python | Langage principal. |
| OSMnx | Récupération et manipulation des réseaux routiers. |
| NetworkX | Théorie des graphes, Dijkstra et circuits eulériens. |
| Matplotlib | Visualisation des graphes. |
| Folium | Génération des cartes interactives. |
| SciPy | Bibliothèque scientifique. |
| python-dotenv | Chargement des variables d'environnement. |

Les dépendances Python sont répertoriées dans `requirements.txt`.

---

## Documentation complémentaire

Le dossier `latex/` contient les documents de référence du projet :

- `projet_ero1_v2.tex` : document source LaTeX.
- `projet_ero1_v2.pdf` : version PDF des notes du projet.

Ces documents présentent notamment les hypothèses économiques, les données de référence et le contexte opérationnel du déneigement à Montréal.

---

## Remarques

- Une connexion Internet est nécessaire pour récupérer les données OpenStreetMap.
- Les paramètres économiques sont configurables dans `.env`.
- Les coefficients d'optimisation doivent toujours avoir une somme égale à 1.
- Les coordonnées des dépôts doivent être fournies en latitude et longitude.
- Les résultats dépendent des données géographiques disponibles au moment de l'exécution.

---
