from mangum import Mangum

from backend.api.app import app

handler = Mangum(app)
