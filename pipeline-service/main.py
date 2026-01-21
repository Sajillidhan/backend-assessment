from fastapi import FastAPI, HTTPException, Query
from typing import Optional
import uvicorn
from database import engine, SessionLocal
from models.customer import Base, Customer
from services.ingestion import ingest_customers_from_flask
from sqlalchemy.orm import Session
from sqlalchemy import func

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Customer Data Pipeline", version="1.0.0")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {
        "message": "Customer Data Pipeline API",
        "endpoints": {
            "ingest": "POST /api/ingest",
            "customers": "GET /api/customers",
            "customer_by_id": "GET /api/customers/{id}"
        }
    }

@app.post("/api/ingest")
async def ingest_data():
    """
    Fetch all customer data from Flask API and ingest into PostgreSQL
    """
    try:
        records_processed = await ingest_customers_from_flask()
        return {
            "status": "success",
            "records_processed": records_processed
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

@app.get("/api/customers")
def get_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100)
):
    """
    Get paginated list of customers from database
    """
    db = SessionLocal()
    try:
        # Get total count
        total = db.query(func.count(Customer.customer_id)).scalar()
        
        # Calculate offset
        offset = (page - 1) * limit
        
        # Get paginated customers
        customers = db.query(Customer).offset(offset).limit(limit).all()
        
        # Convert to dict
        customer_list = []
        for customer in customers:
            customer_list.append({
                "customer_id": customer.customer_id,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "email": customer.email,
                "phone": customer.phone,
                "address": customer.address,
                "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
                "account_balance": float(customer.account_balance) if customer.account_balance else None,
                "created_at": customer.created_at.isoformat() if customer.created_at else None
            })
        
        return {
            "data": customer_list,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str):
    """
    Get a single customer by ID
    """
    db = SessionLocal()
    try:
        customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
        
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        return {
            "data": {
                "customer_id": customer.customer_id,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "email": customer.email,
                "phone": customer.phone,
                "address": customer.address,
                "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
                "account_balance": float(customer.account_balance) if customer.account_balance else None,
                "created_at": customer.created_at.isoformat() if customer.created_at else None
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)