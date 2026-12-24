#!/usr/bin/env bash
# Puts the app online. Run it once, in the terminal at https://shell.azure.com:
#
#   git clone https://github.com/kashish-g1/hidden-ingredient-detector
#   bash hidden-ingredient-detector/deploy/setup.sh
#
# Azure runs the API and GitHub Pages shows the web page. After this, GitHub
# updates both by itself whenever something is merged (see tests.yml).
#
# It's safe to run again. This removes everything that it made on Azure:
#
#   az group delete --name hidden-ingredient-detector

set -euo pipefail

REPO=kashish-g1/hidden-ingredient-detector
NAME=${REPO#*/} # Everything on Azure gets the name of the repository.
REGION=centralindia

step() { printf '\n%s\n' "$1"; }

step "1 of 5: Checking GitHub"
gh auth status >/dev/null 2>&1 ||
  gh auth login --hostname github.com --git-protocol https --web
if ! curl --fail --silent --output /dev/null \
  "https://ghcr.io/token?scope=repository:$REPO:pull"; then
  echo "Azure can't get the app's image yet, because it is private."
  echo "Choose 'Change visibility' on this page, then run this again:"
  echo "https://github.com/users/${REPO%/*}/packages/container/$NAME/settings"
  exit 1
fi

step "2 of 5: Switching on the Azure services (a few minutes the first time)"
az provider register --wait --namespace Microsoft.App
az provider register --wait --namespace Microsoft.ManagedIdentity

step "3 of 5: Starting the API (about three minutes)"
az group create --name "$NAME" --location "$REGION" --output none
az containerapp env create --name "$NAME" --resource-group "$NAME" \
  --location "$REGION" --logs-destination none --output none
# Without visitors no copy runs, and that costs nothing. One copy is enough for
# now. It also keeps the costs small if someone sends a million photos.
az containerapp create --name "$NAME" --resource-group "$NAME" \
  --environment "$NAME" --image "ghcr.io/$REPO:latest" \
  --ingress external --target-port 8000 \
  --cpu 2 --memory 4Gi --env-vars OCR_THREADS=2 \
  --min-replicas 0 --max-replicas 1 --output none
API_URL=https://$(az containerapp show --name "$NAME" --resource-group "$NAME" \
  --query properties.configuration.ingress.fqdn --output tsv)
curl --fail --silent --show-error --max-time 120 --retry 5 --retry-all-errors \
  "$API_URL/api/v1/health"

step "4 of 5: Allowing GitHub to update this app, and nothing else"
az identity create --name github --resource-group "$NAME" --output none
# There is no password. GitHub proves which repository and branch is asking,
# and Azure compares that with this line.
SUBJECT=$(gh api "repos/$REPO" --jq \
  '"repo:\(.owner.login)@\(.owner.id)/\(.name)@\(.id):ref:refs/heads/main"')
az identity federated-credential create --name main --identity-name github \
  --resource-group "$NAME" --subject "$SUBJECT" \
  --issuer https://token.actions.githubusercontent.com \
  --audiences api://AzureADTokenExchange --output none
az role assignment create --role Contributor --output none \
  --assignee-principal-type ServicePrincipal \
  --assignee-object-id "$(az identity show --name github \
    --resource-group "$NAME" --query principalId --output tsv)" \
  --scope "$(az group show --name "$NAME" --query id --output tsv)"
gh secret set AZURE_CLIENT_ID --repo "$REPO" --body "$(az identity show \
  --name github --resource-group "$NAME" --query clientId --output tsv)"
gh secret set AZURE_TENANT_ID --repo "$REPO" \
  --body "$(az account show --query tenantId --output tsv)"
gh secret set AZURE_SUBSCRIPTION_ID --repo "$REPO" \
  --body "$(az account show --query id --output tsv)"
gh variable set API_URL --repo "$REPO" --body "$API_URL"

step "5 of 5: Letting GitHub put everything online (about five minutes)"
gh api --silent "repos/$REPO/pages" 2>/dev/null ||
  gh api --silent "repos/$REPO/pages" --method POST --field build_type=workflow
gh workflow run tests.yml --repo "$REPO" --ref main
sleep 10 # It takes GitHub a moment to start the run.
RUN=$(gh run list --repo "$REPO" --workflow tests.yml --limit 1 \
  --event workflow_dispatch --json databaseId --jq '.[0].databaseId')
gh run watch "$RUN" --repo "$REPO" --exit-status

PAGE=$(gh api "repos/$REPO/pages" --jq .html_url)
curl --fail --silent --show-error --output /dev/null \
  --retry 10 --retry-delay 5 --retry-all-errors "$PAGE"
step "Your app is online: $PAGE"
