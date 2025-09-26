import os
from fastapi import FastAPI, File, UploadFile, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging
from datetime import datetime
from PIL import Image
from io import BytesIO
from dotenv import load_dotenv
from services.vin_service import vin_service
from services.llm_service import llm_service
from services.vin_assessment_service import vin_assessment_service

# Define preprocessing service inline to avoid import issues
from dataclasses import dataclass
from typing import List as _List
from PIL import Image as _Image

@dataclass
class ImageVariant:
    image: _Image.Image
    name: str

class ImagePreprocessingService:
    def __init__(self):
        pass
    
    def process_image(self, image: _Image.Image) -> _List[ImageVariant]:
        """2x zoom using PIL LANCZOS"""
        try:
            w, h = image.size
            zoomed = image.resize((w * 2, h * 2), _Image.Resampling.LANCZOS)
            return [ImageVariant(image=zoomed, name="zoom_2x")]
        except Exception as e:
            logger.error(f"Zoom failed: {e}")
            return [ImageVariant(image=image, name="fallback_original")]
from models.vin_models import VINData
from models.api_models import (
    VINExtractionResponse,
    HealthCheckResponse,
    VINSuccessResponse,
)
from auth import verify_token

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="VIN Extractor API",
    description="REST API for extracting VIN numbers from vehicle images using EasyOCR + Gemini AI. Requires Bearer token authentication.",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Global exception handler to standardize error response format
    """
    # If detail is a dict (our custom error format), return it directly
    if isinstance(exc.detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail
        )
    
    # If detail is a string (standard HTTPException), wrap it in our format
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "vin_data": None,
            "error": exc.detail
        }
    )


@app.post(
    "/extract-vin/",
    response_model=VINSuccessResponse,
    responses={
        200: {
            "description": "VIN successfully extracted",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "vin_detected": True,
                        "vin_not_present": False,
                        "vin_blurry": False,
                        "vin_data": {
                            "vin": "1FUJA6AV96LV61344",
                            "vehicle_info": {
                                "make": "FREIGHTLINER",
                                "model": "Columbia",
                                "year": "2006",
                                "manufacturer": "DAIMLER TRUCK NORTH AMERICA LLC",
                                "vehicle_type": "TRUCK",
                                "body_class": "Truck-Tractor",
                                "series": "120",
                                "engine_cylinders": "6",
                                "engine_model": "Cat C15 (Displacement 14.6 L pre 2008/15.2 L)",
                                "fuel_type_primary": "Diesel",
                                "drive_type": "6x4",
                                "gvwr": "Class 8: 33,001 lb and above (14,969 kg and above)",
                                "plant_city": "CLEVELAND",
                                "plant_state": "NORTH CAROLINA",
                                "plant_country": "UNITED STATES (USA)"
                            }
                        }
                    }
                }
            }
        },
        400: {
            "description": "Client error - various VIN extraction failures",
            "content": {
                "application/json": {
                    "examples": {
                        "no_vin_detected": {
                            "summary": "No VIN detected in image",
                            "value": {
                                "success": False,
                                "vin_detected": False,
                                "vin_not_present": True,
                                "vin_blurry": False,
                                "vin_data": None,
                                "error": "No VIN detected in the image. This image does not appear to contain a Vehicle Identification Number. Please provide an image that contains a VIN."
                            }
                        },
                        "vin_blurry": {
                            "summary": "VIN too blurry to extract",
                            "value": {
                                "success": False,
                                "vin_detected": False,
                                "vin_not_present": False,
                                "vin_blurry": True,
                                "vin_data": None,
                                "error": "Image quality is too poor for VIN extraction. The VIN appears blurry or unclear. Please provide a clearer image."
                            }
                        },
                        "extraction_failed": {
                            "summary": "VIN extraction failed after assessment",
                            "value": {
                                "success": False,
                                "vin_detected": False,
                                "vin_not_present": False,
                                "vin_blurry": True,
                                "vin_data": None,
                                "error": "No VIN found in image. This might be an incomplete image or half image, try again with a clearer image."
                            }
                        },
                        "invalid_file": {
                            "summary": "Invalid file or file type",
                            "value": {
                                "success": False,
                                "vin_data": None,
                                "error": "File must be an image"
                            }
                        }
                    }
                }
            }
        },
        401: {
            "description": "Authentication required",
            "content": {
                "application/json": {
                    "examples": {
                        "missing_token": {
                            "summary": "Authorization header missing",
                            "value": {
                                "detail": "Authorization header missing"
                            }
                        },
                        "invalid_token": {
                            "summary": "Invalid authentication token",
                            "value": {
                                "detail": "Invalid authentication token"
                            }
                        }
                    }
                }
            }
        },
        500: {
            "description": "Internal server error",
            "content": {
                "application/json": {
                    "example": {
                        "success": False,
                        "vin_data": None,
                        "error": "Internal server error occurred while processing image"
                    }
                }
            }
        }
    }
)
async def extract_vin_from_image(file: UploadFile = File(...), _: bool = Depends(verify_token)):
    """
    Extract single VIN number from uploaded image using EasyOCR + Gemini AI and decode vehicle information using NHTSA API
    """
    logger.info("=== VIN Extraction Request Started ===")
    start_time = datetime.now()

    # Validate file
    if not file.filename:
        logger.warning("No file selected")
        raise HTTPException(status_code=400, detail="No file selected")

    if not file.content_type or not file.content_type.startswith("image/"):
        logger.warning(f"Invalid file type: {file.content_type}")
        raise HTTPException(status_code=400, detail="File must be an image")

    logger.info(f"Processing file: {file.filename}, Content-Type: {file.content_type}")

    try:
        # Read image file
        logger.info("Reading image file...")
        contents = await file.read()
        logger.info(f"Image file read successfully, size: {len(contents)} bytes")

        # Convert bytes to PIL Image
        logger.info("Converting to PIL Image...")
        image = Image.open(BytesIO(contents))
        logger.info(f"PIL Image created, size: {image.size}, mode: {image.mode}")

        # Convert image to grayscale
        logger.info("Converting image to grayscale...")
        if image.mode != 'L':  # L mode is grayscale
            image = image.convert('L')
            logger.info(f"Image converted to grayscale, new mode: {image.mode}")
        else:
            logger.info("Image is already in grayscale mode")

        # Use new image preprocessing service for enhanced VIN extraction
        logger.info("Starting enhanced image preprocessing pipeline...")
        preprocessing_service = ImagePreprocessingService()
        variants = preprocessing_service.process_image(image)
        logger.info(f"Preprocessing completed, generated {len(variants)} variants")

        # Extract VIN using multiple variants
        vin = llm_service.extract_vin_from_multiple_variants(variants)

        # Check if VIN was found
        if vin is None:
            logger.warning("No VIN found in image")
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.info(
                f"=== VIN Extraction Request Completed (Failed) - Time: {processing_time:.2f}s ==="
            )
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "vin_detected": False,
                    "vin_not_present": False,
                    "vin_blurry": True,
                    "vin_data": None,
                    "error": "No VIN found in image. This might be an incomplete image or half image, try again with a clearer image.",
                    "variants_processed": len(variants),
                    "variant_names": [getattr(v, 'name', f'variant_{i}') for i, v in enumerate(variants)]
                }
            )

        # Decode VIN using NHTSA API
        vehicle_info = vin_service.decode_vin_with_nhtsa(vin)

        # Enforce VPIC decode validity: fail if essential fields missing/unknown
        make_ok = bool(vehicle_info.make and vehicle_info.make.strip() and vehicle_info.make.strip().upper() != "UNKNOWN")
        model_ok = bool(vehicle_info.model and vehicle_info.model.strip() and vehicle_info.model.strip().upper() != "UNKNOWN")
        year_ok = bool(vehicle_info.year and vehicle_info.year.strip() and vehicle_info.year.strip().upper() != "UNKNOWN")
        if not (make_ok and model_ok and year_ok):
            logger.warning("VPIC decode returned empty/unknown essential fields; treating as invalid VIN")
            processing_time = (datetime.now() - start_time).total_seconds()
            logger.info(
                f"=== VIN Extraction Request Completed (Invalid VPIC) - Time: {processing_time:.2f}s ==="
            )
            raise HTTPException(
                status_code=400,
                detail={
                    "success": False,
                    "vin_detected": False,
                    "vin_not_present": False,
                    "vin_blurry": False,
                    "vin_data": None,
                    "error": "VIN failed validation against NHTSA (empty or unknown vehicle data).",
                    "variants_processed": len(variants),
                    "variant_names": [getattr(v, 'name', f'variant_{i}') for i, v in enumerate(variants)]
                }
            )

        # Create VIN data model
        vin_data = VINData(vin=vin, vehicle_info=vehicle_info)

        processing_time = (datetime.now() - start_time).total_seconds()
        logger.info(
            f"=== VIN Extraction Request Completed Successfully - Time: {processing_time:.2f}s ==="
        )
        logger.info(
            f"Final result: VIN={vin}, Make={vehicle_info.make}, Model={vehicle_info.model}, Year={vehicle_info.year}"
        )

        # Create success response
        success_response = VINExtractionResponse(
            success=True, 
            vin_data=vin_data.to_dict(),
            vin_detected=True,
            vin_not_present=False,
            vin_blurry=False,
            variants_processed=len(variants),
            variant_names=[getattr(v, 'name', f'variant_{i}') for i, v in enumerate(variants)]
        )
        return success_response.to_dict()

    except HTTPException:
        raise
    except Exception as e:
        processing_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"Unexpected error during image processing: {str(e)}")
        logger.info(
            f"=== VIN Extraction Request Completed (Error) - Time: {processing_time:.2f}s ==="
        )

        raise HTTPException(
            status_code=500,
            detail="Internal server error occurred while processing image",
        )

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    logger.info("Health check endpoint accessed")
    health_response = HealthCheckResponse(success=True)
    return health_response.to_dict()


if __name__ == "__main__":

    logger.info("Starting VIN Extractor API server...")
    port = int(os.getenv("API_PORT"))
    logger.info(f"Server will be available at http://{os.getenv('API_HOST')}:{port}")
    uvicorn.run(app, host=os.getenv("API_HOST"), port=port)
