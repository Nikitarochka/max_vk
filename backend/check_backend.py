from sqlmodel import Session, select

from app.database import engine
from app.models import Task

with Session(engine) as session:
    tasks = session.exec(select(Task)).all()
    print(f"seeded tasks: {len(tasks)}")
