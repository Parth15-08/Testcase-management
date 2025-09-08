from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.types import JSON
from .db import Base

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    domain: Mapped[str | None] = mapped_column(String(100))

    artifacts: Mapped[list["Artifact"]] = relationship(back_populates="project", cascade="all,delete-orphan")
    testsuites: Mapped[list["TestSuite"]] = relationship(back_populates="project", cascade="all,delete-orphan")

class Artifact(Base):
    __tablename__ = "artifacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(50))  # e.g. "requirements", "user_story", "code_ref"
    content: Mapped[str] = mapped_column(Text)

    project: Mapped["Project"] = relationship(back_populates="artifacts")

class TestSuite(Base):
    __tablename__ = "testsuites"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    extra_metadata: Mapped[dict | None] = mapped_column(JSON)

    project: Mapped["Project"] = relationship(back_populates="testsuites")
    testcases: Mapped[list["TestCase"]] = relationship(back_populates="testsuite", cascade="all,delete-orphan")

class TestCase(Base):
    __tablename__ = "testcases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    testsuite_id: Mapped[int] = mapped_column(ForeignKey("testsuites.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    steps: Mapped[list[str]] = mapped_column(JSON)              # list[str]
    expected_result: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(5))            # P0/P1/P2/P3
    tags: Mapped[list[str] | None] = mapped_column(JSON)        # list[str]
    requirement_ids: Mapped[list[str] | None] = mapped_column(JSON)

    testsuite: Mapped["TestSuite"] = relationship(back_populates="testcases")
