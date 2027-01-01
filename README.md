# Ero1: Optimisation hivernale

## Installation

```
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Lancement

```
./launch.sh
```

Le script propose des scénarios (qui fixent les poids fD, fW, fp) ou un mode manuel, puis exécute
le solveur sur les secteurs définis dans .env.

Les poids doivent vérifier fD + fW + fp = 1.

## Sorties

- Cartes interactives : output/`<secteur>`/map.html (tournées des
  déneigeuses), ouvertes automatiquement dans le navigateur.
- Images : output/`<secteur>`/step2.png (graphe enrichi par priorité) et
  step3.png (graphe eulérisé).
- Indicateurs de validation : output/indicators.csv, une ligne par
  secteur, régénérée à chaque exécution.
