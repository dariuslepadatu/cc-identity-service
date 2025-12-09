from flask import Blueprint, jsonify, request

from init.instances import logger
from ops_id.id_handlers import register_handler, login_handler, validate_handler, refresh_token_handler, get_users_handler

from utils import lower_req

ops_id = Blueprint('ops_id', __name__)

@ops_id.route('/register', methods=['POST'])
def register():
    try:
        result, status_code = register_handler(lower_req(request))
        return jsonify(result), status_code
    except Exception as e:
        logger.error(str(e))
        return {'error': 'Unknown server error'}, 500


@ops_id.route('/login', methods=['POST'])
def login():
    try:
        result, status_code = login_handler(lower_req(request))
        return jsonify(result), status_code
    except Exception as e:
        logger.error(str(e))
        return {'error': 'Unknown server error'}, 500

@ops_id.route('/validate', methods=['POST'])
def validate():
    try:
        result, status_code = validate_handler(request)
        return jsonify(result), status_code
    except Exception as e:
        logger.error(str(e))
        return {'error': 'Unknown server error'}, 500

@ops_id.route('/refresh_token', methods=['POST'])
def refresh_token():
    try:
        result, status_code = refresh_token_handler(lower_req(request))
        return jsonify(result), status_code
    except Exception as e:
        logger.error(str(e))
        return {'error': 'Unknown server error'}, 500

@ops_id.route('/get_users', methods=['GET'])
def get_users():
    try:
        result, status_code = get_users_handler(lower_req(request))
        return jsonify(result), status_code
    except Exception as e:
        logger.error(str(e))
        return {'error': 'Unknown server error'}, 500