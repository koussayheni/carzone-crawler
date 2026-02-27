#!/bin/bash
set -e

# Script d'entrée pour configurer dynamiquement le proxy
echo "🚀 Démarrage du conteneur crawler"

# Afficher la configuration
echo "Configuration:"
echo "  - URL de départ: ${START_URL:-Non définie}"
echo "  - Pages max: ${MAX_PAGES:-200}"
echo "  - Proxy HTTP: ${HTTP_PROXY:-Non configuré}"
echo "  - Proxy HTTPS: ${HTTPS_PROXY:-Non configuré}"
echo "  - Répertoire de sortie: ${OUTPUT_DIR:-/data}"

# Vérifier que le répertoire de sortie est accessible
if [ ! -w "${OUTPUT_DIR:-/data}" ]; then
    echo "❌ Erreur: Le répertoire ${OUTPUT_DIR:-/data} n'est pas accessible en écriture"
    exit 1
fi

# Si un proxy est défini via HTTP_PROXY mais pas via HTTPS_PROXY, utiliser le même
if [ -n "$HTTP_PROXY" ] && [ -z "$HTTPS_PROXY" ]; then
    export HTTPS_PROXY="$HTTP_PROXY"
    echo "ℹ️  HTTPS_PROXY configuré avec la même valeur que HTTP_PROXY"
fi

# Afficher un résumé
echo ""
echo "📋 Résumé de la configuration:"
echo "   - URL: $START_URL"
echo "   - Pages à crawler: $MAX_PAGES"
echo "   - Proxy: ${HTTP_PROXY:-Aucun}"
echo "   - Sortie: ${OUTPUT_DIR} (monté sur l'hôte)"

echo ""
echo "🕷️  Démarrage du crawl..."
echo ""

# Exécuter la commande passée en argument
exec "$@"