from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class CampaignBrief(Base):
    __tablename__ = "campaign_briefs"

    id = Column(Integer, primary_key=True, index=True)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # TODO: Add full fields corresponding to schemas and relationships
