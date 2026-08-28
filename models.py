from sqlalchemy import Column, Integer, String, Float
from database import Base


class Product(Base):

    __tablename__ = "products"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String,
        nullable=False
    )

    price = Column(
        Float,
        nullable=False
    )

    description = Column(
        String,
        nullable=False
    )

    target = Column(
        String,
        default=""
    )

    stock = Column(
        Integer,
        default=0
    )

    category = Column(
        String,
        default=""
    )

    delivery_charge = Column(
        Float,
        default=0
    )

    payment_link = Column(
        String,
        default=""
    )