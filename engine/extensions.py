from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_sock import Sock

db = SQLAlchemy()
jwt = JWTManager()
sock = Sock()