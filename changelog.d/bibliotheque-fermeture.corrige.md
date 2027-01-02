**Fermer Laser Studio Pro juste après son ouverture n'attend plus les vignettes de la bibliothèque.** Au premier
démarrage, elles se calculent en arrière-plan ; la fermeture interrompt maintenant ce calcul, qui reprendra la fois suivante.
Code : `controllers/generators.py`. Tests : `test_generators_controller.py`.
