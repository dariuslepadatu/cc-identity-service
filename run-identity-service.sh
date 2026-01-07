#!/bin/bash
set -euo pipefail

IMAGE_NAME="cc-identity-service"
NAMESPACE="cc"
DELETE_LAST_IMAGE=true

if [ "${DELETE_LAST_IMAGE}" = true ]; then
  echo "Deleting last ${IMAGE_NAME} image (if exists)"
  docker rmi -f "${IMAGE_NAME}" 2>/dev/null || true
fi

echo "Building image ${IMAGE_NAME}"
docker build -t "${IMAGE_NAME}" .

echo "Ensuring namespace ${NAMESPACE}"
kubectl create namespace "${NAMESPACE}" 2>/dev/null || true

echo "Deploying Keycloak"
kubectl apply -f k8s/keycloak-pvc.yaml
kubectl apply -f k8s/keycloak-svc.yaml
kubectl apply -f k8s/keycloak-deploy.yaml

echo "Updating ConfigMap ${IMAGE_NAME}-config from .env"
kubectl create configmap "${IMAGE_NAME}-config" --from-env-file=.env \
  -n "${NAMESPACE}" -o yaml --dry-run=client | kubectl apply -f -

echo "Deploying identity service + ServiceMonitor"
kubectl apply -f k8s/cc-identity-service-deploy.yaml
kubectl apply -f k8s/cc-identity-service-svc.yaml
kubectl apply -f k8s/cc-identity-service-servicemonitor.yaml

echo "Waiting for rollout"
kubectl rollout status deploy/cc-identity-service -n "${NAMESPACE}"

echo "Done."
