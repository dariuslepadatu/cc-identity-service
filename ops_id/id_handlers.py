from functools import wraps

import requests
from flask import Blueprint, jsonify, request, current_app as app
from utils import get_safe
from init.instances import logger


def get_admin_token():

    # Data for getting the token
    payload = {
        'client_id': 'admin-cli',
        'username': app.config['KEYCLOAK_ADMIN_USERNAME'],
        'password': app.config['KEYCLOAK_ADMIN_PASSWORD'],
        'grant_type': 'password'
    }

    # Send request to get the admin token
    try:
        response = requests.post(app.config['ADMIN_TOKEN_URL'], data=payload)
        if response.status_code == 200:
            return response.json()['access_token']
        else:
            return None
    except Exception as e:
        print(f"Error getting admin token: {str(e)}")
        return None

def token_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'Authorization header is missing'}), 401

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != 'bearer':
            return jsonify({'error': 'Authorization header must be in Bearer <token> format'}), 401

        token = parts[1]

        payload = {
            'token': token,
            'client_id': app.config['KEYCLOAK_CLIENT_ID'],
            'client_secret': app.config['KEYCLOAK_CLIENT_SECRET']
        }
        try:
            response = requests.post(app.config['INTROSPECT_URL'], data=payload)
            if response.status_code == 200:
                introspection_data = response.json()
                if introspection_data.get('active'):
                    request.user_id = introspection_data.get('sub')
                    request.username = introspection_data.get('username')
                    return f(*args, **kwargs)
                else:
                    return jsonify({'error': 'Token is invalid or expired'}), 401
            else:
                return jsonify({'error': 'Failed to introspect token', 'details': response.json()}), response.status_code

        except Exception as e:
            return jsonify({'error': str(e)}), 401

    return decorated_function

def register_handler(rx):
    username = get_safe(rx, 'username')
    email = get_safe(rx, 'email')
    password = get_safe(rx, 'password')
    first_name = get_safe(rx, 'first_name')
    last_name = get_safe(rx, 'last_name')

    if not username or not email or not password or not first_name or not last_name:
        return {'error': 'Missing parameters'}, 400

    # Get admin token
    admin_token = get_admin_token()
    if not admin_token:
        return {'error': 'Failed to get admin token'}, 500

    # Headers for the user creation request
    headers = {
        'Authorization': f'Bearer {admin_token}',
        'Content-Type': 'application/json'
    }

    # User data payload
    user_data = {
        'username': username,
        'email': email,
        'enabled': True,
        'firstName': first_name,
        'lastName': last_name,
        'credentials': [{
            'type': 'password',
            'value': password,
            'temporary': False
        }]
    }

    # Send POST request to create user
    try:
        response = requests.post(app.config['USER_URL'], headers=headers, json=user_data)
        print(response)
        if response.status_code == 201:
            return {'message': 'User created successfully'}, 201
        elif response.status_code == 409:
            return {'error': response.json()['errorMessage']}, 409
        else:
            return {'error': 'Failed to create user', 'details': response.json()}, response.status_code
    except Exception as e:
        print(e)
        return {'error': str(e)}, 500


def login_handler(rx):
    username = get_safe(rx, 'username')
    password = get_safe(rx, 'password')

    if not username  or not password:
        return {'error': 'Missing parameters'}, 400

    # Request payload
    payload = {
        'client_id': app.config['KEYCLOAK_CLIENT_ID'],
        'username': username,
        'password': password,
        'client_secret': app.config['KEYCLOAK_CLIENT_SECRET'],
        'grant_type': 'password'
    }

    try:
        response = requests.post(app.config['USER_TOKEN_URL'], data=payload)

        # If successful, return tokens
        if response.status_code == 200:
            tokens = response.json()
            return {
                'access_token': tokens['access_token'],
                'refresh_token': tokens['refresh_token'],
                'expires_in': tokens['expires_in'],
                'refresh_expires_in': tokens['refresh_expires_in']
            }, 200

        # If login fails
        else:
            return {'error': 'Invalid credentials or login failed'}, 402

    except Exception as e:
        return {'error': str(e)}, 500


def validate_handler(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return {'error': 'Authorization header is missing'}, 401

    parts = auth_header.split()

    if len(parts) != 2 or parts[0].lower() != 'bearer':
        return {'error': 'Authorization header must be in Bearer <token> format'}, 401

    token = parts[1]

    # Request payload
    payload = {
        'token': token,
        'client_id': app.config['KEYCLOAK_CLIENT_ID'],
        'client_secret': app.config['KEYCLOAK_CLIENT_SECRET']
    }

    try:
        response = requests.post(app.config['INTROSPECT_URL'], data=payload)

        if response.status_code == 200:
            introspection_data = response.json()
            if introspection_data.get('active'):
                return {'username': introspection_data['username'], 'id': introspection_data['sub']}, 200
            else:
                return {'error': 'Token is invalid or expired'}, 401
        else:
            return {'error': 'Failed to introspect token', 'details': response.json()}, response.status_code

    except Exception as e:
        return {'error': str(e)}, 500


def refresh_token_handler(rx):
    refresh_token = get_safe(rx, 'refresh_token')
    if not refresh_token:
        return {'error': 'Missing parameters'}, 400

    payload = {
        'grant_type': 'refresh_token',
        'refresh_token': refresh_token,
        'client_id': app.config['KEYCLOAK_CLIENT_ID'],
        'client_secret': app.config['KEYCLOAK_CLIENT_SECRET']
    }

    try:
        response = requests.post(app.config['USER_TOKEN_URL'], data=payload)
        if response.status_code == 200:
            token_data = response.json()
            return {
                'access_token': token_data.get('access_token'),
                'refresh_token': token_data.get('refresh_token'),
                'expires_in': token_data.get('expires_in')
            }, 200
        else:
            return {'error': 'Failed to refresh token', 'details': response.json()}, response.status_code

    except Exception as e:
        return {'error': str(e)}, 500


@token_required
def get_users_handler():
    admin_token = get_admin_token()
    if not admin_token:
        return {'error': 'Failed to get admin token'}, 500

    headers = {
        'Authorization': f'Bearer {admin_token}',
        'Content-Type': 'application/json'
    }

    try:
        response = requests.get(app.config['USER_URL'], headers=headers)
        if response.status_code == 200:
            users = response.json()
            result = [{
                "id": u.get("id"),
                "username": u.get("username"),
                "email": u.get("email")
            } for u in users if u.get("id") and u.get("username")]

            return {'users': result}, 200

        return {'error': 'Failed to fetch users from Keycloak', 'details': response.json()}, response.status_code
    except Exception as e:
        return {'error': f'Error: {str(e)}'}, 500
