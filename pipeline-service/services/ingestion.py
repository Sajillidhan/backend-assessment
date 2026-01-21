import httpx
import os
from datetime import datetime
from database import SessionLocal
from models.customer import Customer
from sqlalchemy.dialects.postgresql import insert

FLASK_API_URL = os.getenv("FLASK_API_URL", "http://mock-server:5000")

async def ingest_customers_from_flask():
    """
    Fetch all customers from Flask API with automatic pagination
    and upsert them into PostgreSQL database
    """
    all_customers = []
    page = 1
    limit = 10
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            try:
                # Fetch page from Flask API
                response = await client.get(
                    f"{FLASK_API_URL}/api/customers",
                    params={"page": page, "limit": limit}
                )
                response.raise_for_status()
                
                data = response.json()
                customers = data.get("data", [])
                
                if not customers:
                    break
                
                all_customers.extend(customers)
                
                # Check if we've fetched all records
                if len(all_customers) >= data.get("total", 0):
                    break
                
                page += 1
                
            except Exception as e:
                raise Exception(f"Failed to fetch from Flask API: {str(e)}")
    
    # Upsert customers into database
    db = SessionLocal()
    try:
        for customer_data in all_customers:
            # Convert date strings to proper types
            date_of_birth = None
            if customer_data.get("date_of_birth"):
                date_of_birth = datetime.strptime(
                    customer_data["date_of_birth"], "%Y-%m-%d"
                ).date()
            
            created_at = None
            if customer_data.get("created_at"):
                created_at = datetime.fromisoformat(
                    customer_data["created_at"].replace("Z", "+00:00")
                )
            
            # Prepare customer data
            customer_dict = {
                "customer_id": customer_data["customer_id"],
                "first_name": customer_data["first_name"],
                "last_name": customer_data["last_name"],
                "email": customer_data["email"],
                "phone": customer_data.get("phone"),
                "address": customer_data.get("address"),
                "date_of_birth": date_of_birth,
                "account_balance": customer_data.get("account_balance"),
                "created_at": created_at
            }
            
            # Upsert (insert or update if exists)
            stmt = insert(Customer).values(**customer_dict)
            stmt = stmt.on_conflict_do_update(
                index_elements=["customer_id"],
                set_={
                    "first_name": stmt.excluded.first_name,
                    "last_name": stmt.excluded.last_name,
                    "email": stmt.excluded.email,
                    "phone": stmt.excluded.phone,
                    "address": stmt.excluded.address,
                    "date_of_birth": stmt.excluded.date_of_birth,
                    "account_balance": stmt.excluded.account_balance,
                    "created_at": stmt.excluded.created_at
                }
            )
            db.execute(stmt)
        
        db.commit()
        return len(all_customers)
        
    except Exception as e:
        db.rollback()
        raise Exception(f"Database upsert failed: {str(e)}")
    finally:
        db.close()