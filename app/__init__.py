from flask import Flask
from .config import Settings

def create_app():
    app = Flask(__name__, static_folder='ui/static', template_folder='ui/templates')
    app.config['JSON_SORT_KEYS'] = False
    app.config['JSONIFY_PRETTYPRINT_REGULAR'] = True
    app.settings = Settings.load()
    return app
