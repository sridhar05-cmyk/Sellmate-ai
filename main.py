import os
import io

from dotenv import load_dotenv
from google import genai

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from PIL import Image

from database import SessionLocal, Base, engine
from models import Product as ProductDB


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("WARNING: GEMINI_API_KEY is not set in .env")


# =========================================================
# GEMINI
# =========================================================

client = genai.Client(
    api_key=GEMINI_API_KEY
)


# =========================================================
# FASTAPI
# =========================================================

app = FastAPI(
    title="SellMate AI",
    description="AI Marketing Assistant for Online Sellers",
    version="1.1.0"
)


# =========================================================
# DATABASE
# =========================================================

Base.metadata.create_all(bind=engine)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# PRODUCT MODEL
# =========================================================

class ProductCreate(BaseModel):
    name: str
    price: float
    description: str
    target: str = ""
    stock: int = 0
    category: str = ""
    delivery_charge: float = 0
    payment_link: str = ""


# =========================================================
# HOME
# =========================================================

@app.get("/")
def home():
    return {
        "success": True,
        "message": "SellMate AI is running!"
    }


# =========================================================
# GENERATE FROM PRODUCT DETAILS
# =========================================================

@app.post("/generate")
def generate_content(product: ProductCreate):

    prompt = f"""
You are SellMate AI, a professional AI marketing assistant.

Create attractive and persuasive marketing content for this product.

Product Name:
{product.name}

Price:
₹{product.price}

Description:
{product.description}

Target Audience:
{product.target}

Category:
{product.category}

Generate:

1. Product Name
2. Product Description
3. Instagram Caption
4. 10 Hashtags
5. WhatsApp Selling Message
6. Advertisement Headline
7. Advertisement Description

Rules:
- Make the content attractive and professional.
- Make it suitable for online selling.
- Keep the language simple and persuasive.
- Do not invent important product specifications.
- Clearly mention the price.
- Add a strong call-to-action.
"""

    try:

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        if not response.text:
            return {
                "success": False,
                "error": "Gemini returned an empty response."
            }

        return {
            "success": True,
            "result": response.text
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }


# =========================================================
# GENERATE FROM PHOTO
# =========================================================

@app.post("/generate-from-photo")
async def generate_from_photo(
    file: UploadFile = File(...)
):

    try:

        image_bytes = await file.read()

        image = Image.open(
            io.BytesIO(image_bytes)
        )

        prompt = """
You are SellMate AI, a professional AI marketing assistant.

Analyze the uploaded product image.

Generate:

1. Product Name
2. Product Description
3. Instagram Caption
4. 10 Hashtags
5. WhatsApp Selling Message
6. Advertisement Headline
7. Advertisement Description
8. Suggested Target Audience

Rules:

- Carefully analyze the product image.
- Do not invent important specifications that cannot reasonably
  be identified from the image.
- Make the content attractive and suitable for online selling.
- Keep the language simple and persuasive.
- Include a clear call-to-action.
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[
                prompt,
                image
            ]
        )

        if not response.text:
            return {
                "success": False,
                "error": "Gemini returned an empty response."
            }

        return {
            "success": True,
            "result": response.text
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }


# =========================================================
# ADD PRODUCT
# =========================================================

@app.post("/products")
def add_product(product: ProductCreate):

    db = SessionLocal()

    try:

        new_product = ProductDB(
            name=product.name,
            price=product.price,
            description=product.description,
            target=product.target,
            stock=product.stock,
            category=product.category,
            delivery_charge=product.delivery_charge,
            payment_link=product.payment_link
        )

        db.add(new_product)
        db.commit()
        db.refresh(new_product)

        return {
            "success": True,
            "message": "Product added successfully",
            "product": {
                "id": new_product.id,
                "name": new_product.name,
                "price": new_product.price,
                "description": new_product.description,
                "target": new_product.target,
                "stock": new_product.stock,
                "category": new_product.category,
                "delivery_charge": new_product.delivery_charge,
                "payment_link": new_product.payment_link
            }
        }

    except Exception as e:

        db.rollback()

        return {
            "success": False,
            "error": str(e)
        }

    finally:

        db.close()


# =========================================================
# GET ALL PRODUCTS
# =========================================================

@app.get("/products")
def get_products():

    db = SessionLocal()

    try:

        products = db.query(ProductDB).all()

        return {
            "success": True,
            "count": len(products),
            "products": [
                {
                    "id": product.id,
                    "name": product.name,
                    "price": product.price,
                    "description": product.description,
                    "target": product.target,
                    "stock": product.stock,
                    "category": product.category,
                    "delivery_charge": product.delivery_charge,
                    "payment_link": product.payment_link
                }
                for product in products
            ]
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }

    finally:

        db.close()



# =========================================================
# UPDATE PRODUCT
# =========================================================

@app.put("/products/{product_id}")
def update_product(product_id: int, product: ProductCreate):

    db = SessionLocal()

    try:
        existing_product = db.query(ProductDB).filter(
            ProductDB.id == product_id
        ).first()

        if not existing_product:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        existing_product.name = product.name
        existing_product.price = product.price
        existing_product.description = product.description
        existing_product.target = product.target
        existing_product.stock = product.stock
        existing_product.category = product.category
        existing_product.delivery_charge = product.delivery_charge
        existing_product.payment_link = product.payment_link

        db.commit()
        db.refresh(existing_product)

        return {
            "success": True,
            "message": "Product updated successfully",
            "product": {
                "id": existing_product.id,
                "name": existing_product.name,
                "price": existing_product.price,
                "description": existing_product.description,
                "target": existing_product.target,
                "stock": existing_product.stock,
                "category": existing_product.category,
                "delivery_charge": existing_product.delivery_charge,
                "payment_link": existing_product.payment_link
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        return {
            "success": False,
            "error": str(e)
        }

    finally:
        db.close()


# =========================================================
# DELETE PRODUCT
# =========================================================

@app.delete("/products/{product_id}")
def delete_product(product_id: int):

    db = SessionLocal()

    try:

        product = db.query(ProductDB).filter(
            ProductDB.id == product_id
        ).first()

        if not product:

            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        db.delete(product)
        db.commit()

        return {
            "success": True,
            "message": "Product deleted successfully"
        }

    except HTTPException:

        raise

    except Exception as e:

        db.rollback()

        return {
            "success": False,
            "error": str(e)
        }

    finally:

        db.close()