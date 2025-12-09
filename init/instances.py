from flask_cors import CORS

from init import Config
from init.logger import Logger

cors = CORS(resources={r"/*": {"origins": "*"}})
logger = Logger(log_file="app.log")

