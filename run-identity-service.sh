#!/bin/bash

IMAGE_NAME=cc-identity-service
DELETE_LAST_IMAGE=true
NAMESPACE=cc


if [ "$DELETE_LAST_IMAGE" = true ]; then
  echo "Deleting last $IMAGE_NAME image"
  docker rmi $IMAGE_NAME
fi

echo "Building image $IMAGE_NAME"

docker build -t $IMAGE_NAME .

echo "Creating namespace $NAMESPACE if it doesn't exist"

kubectl create namespace $NAMESPACE 2> /dev/null

echo "Deploying Keycloak"

kubectl apply -f k8s/keycloak-pvc.yaml
kubectl apply -f k8s/keycloak-svc.yaml
kubectl apply -f k8s/keycloak-deploy.yaml

echo "Updating configmap $IMAGE_NAME-config"

kubectl create configmap $IMAGE_NAME-config --from-env-file=.env \
  -n $NAMESPACE -o yaml --dry-run=client | kubectl apply -f -

echo "Deploying cc-identity-service"
kubectl apply -f k8s/cc-identity-service-deploy.yaml
kubectl apply -f k8s/cc-identity-service-svc.yaml



