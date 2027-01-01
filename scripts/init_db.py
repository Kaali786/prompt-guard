from app.db.session import Base, get_engine
import app.db.model  # noqa: F401  (registers the tables)

Base.metadata.create_all(get_engine())
print("Database initialised")