# TODO - Amélioration du score global et haute confiance

## Objectif
Permettre au bot d'exécuter les trades à haute confiance IA (> 0.9) tout en
conservant un score global multi-métriques précis (argent réel).

## Étapes

- [x] Analyser le code (score.py, filter.py, trade_executor.py, settings.py)
- [x] Valider le plan avec l'utilisateur
- [x] **1. config/settings.py** : rééquilibrer les poids du score global
      (IA 0.30 -> 0.40) et ajouter `HIGH_CONFIDENCE_OVERRIDE = 0.90`
- [x] **2. strategy/score.py** : courbe `score_ia` non-linéaire agressive
      (0.80 -> 0.40, 0.90 -> 0.80, 1.0 -> 1.0)
- [x] **3. execution/trade_executor.py** : règle d'exception haute confiance
      (bypass score global SAUF protections : news high, spread, position,
      DXY contradictoire)
- [x] Vérifier la somme des poids = 1.0
- [x] Tester la fonction `score_ia`
- [x] Lancer les tests existants (tests/test_strategy_score.py) - corrigé
      pour être déterministe (mock du weekend)

