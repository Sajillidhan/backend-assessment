from sqlalchemy import Column, String, Text, Date, DECIMAL, TIMESTAMP
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Customer(Base):
    __tablename__ = "customers"
    
    customer_id = Column(String(50), primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    date_of_birth = Column(Date)
    account_balance = Column(DECIMAL(15, 2))
    created_at = Column(TIMESTAMP)
    
    def __repr__(self):
        return f"<Customer(customer_id='{self.customer_id}', name='{self.first_name} {self.last_name}')>"