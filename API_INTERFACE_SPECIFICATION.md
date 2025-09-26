# VIN Extractor API - Interface Specification

## Overview

The VIN Extractor API is a REST API service that extracts Vehicle Identification Numbers (VINs) from vehicle images using EasyOCR and Gemini AI, then decodes vehicle information using the NHTSA API.

**Version:** 1.0.0  
**Base URL:** `http://{API_HOST}:{API_PORT}`  
**Content-Type:** `application/json` (responses), `multipart/form-data` (requests)

## Authentication

Currently, no authentication is required for API endpoints.

## Endpoints

### 1. Extract VIN from Image

**Endpoint:** `POST /extract-vin/`  
**Description:** Extract VIN number from uploaded image and decode vehicle information  
**Content-Type:** `multipart/form-data`

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | File | Yes | Image file containing VIN (JPEG, PNG, etc.) |

#### Request Example

```bash
curl -X POST "http://localhost:8000/extract-vin/" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@vehicle_image.jpg"
```

#### Response Model

The API returns a standardized response structure with VIN detection flags and optional vehicle data.

##### Success Response (200)

```json
{
  "success": true,
  "vin_detected": true,
  "vin_not_present": false,
  "vin_blurry": false,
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
```

##### Error Response (400) - No VIN Detected

```json
{
  "success": false,
  "vin_detected": false,
  "vin_not_present": true,
  "vin_blurry": false,
  "vin_data": null,
  "error": "No VIN detected in the image. This image does not appear to contain a Vehicle Identification Number. Please provide an image that contains a VIN."
}
```

##### Error Response (400) - VIN Too Blurry

```json
{
  "success": false,
  "vin_detected": false,
  "vin_not_present": false,
  "vin_blurry": true,
  "vin_data": null,
  "error": "Image quality is too poor for VIN extraction. The VIN appears blurry or unclear. Please provide a clearer image."
}
```

##### Error Response (400) - Extraction Failed

```json
{
  "success": false,
  "vin_detected": false,
  "vin_not_present": false,
  "vin_blurry": true,
  "vin_data": null,
  "error": "No VIN found in image. This might be an incomplete image or half image, try again with a clearer image."
}
```

##### Error Response (400) - Invalid File

```json
{
  "success": false,
  "vin_data": null,
  "error": "File must be an image"
}
```

##### Error Response (500) - Internal Server Error

```json
{
  "success": false,
  "vin_data": null,
  "error": "Internal server error occurred while processing image"
}
```

### 2. Health Check

**Endpoint:** `GET /health`  
**Description:** Check API service health status

#### Request Example

```bash
curl -X GET "http://localhost:8000/health" \
  -H "accept: application/json"
```

#### Response (200)

```json
{
  "success": true,
  "status": "healthy"
}
```

## Data Models

### Response Flags

| Field | Type | Description |
|-------|------|-------------|
| `success` | boolean | Overall request success status |
| `vin_detected` | boolean | Whether a VIN was successfully detected and extracted |
| `vin_not_present` | boolean | Whether the image contains no VIN at all |
| `vin_blurry` | boolean | Whether the VIN exists but is too blurry to extract |

### VIN Data Object

| Field | Type | Description |
|-------|------|-------------|
| `vin` | string | The extracted VIN number (17 characters) |
| `vehicle_info` | object | Decoded vehicle information from NHTSA API |

### Vehicle Information Object

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `make` | string | Yes | Vehicle manufacturer (e.g., "FREIGHTLINER") |
| `model` | string | Yes | Vehicle model (e.g., "Columbia") |
| `year` | string | Yes | Model year (e.g., "2006") |
| `manufacturer` | string | Yes | Full manufacturer name |
| `vehicle_type` | string | No | Type of vehicle (e.g., "TRUCK") |
| `body_class` | string | No | Body classification (e.g., "Truck-Tractor") |
| `series` | string | No | Vehicle series |
| `trim` | string | No | Trim level |
| `engine_cylinders` | string | No | Number of engine cylinders |
| `engine_model` | string | No | Engine model description |
| `displacement_l` | string | No | Engine displacement in liters |
| `fuel_type_primary` | string | No | Primary fuel type (e.g., "Diesel") |
| `drive_type` | string | No | Drive configuration (e.g., "6x4") |
| `transmission_style` | string | No | Transmission type |
| `gvwr` | string | No | Gross Vehicle Weight Rating |
| `plant_city` | string | No | Manufacturing plant city |
| `plant_state` | string | No | Manufacturing plant state |
| `plant_country` | string | No | Manufacturing plant country |

## HTTP Status Codes

| Status Code | Description | Usage |
|-------------|-------------|-------|
| 200 | OK | Successful VIN extraction |
| 400 | Bad Request | Client errors (no VIN, blurry image, invalid file) |
| 500 | Internal Server Error | Server-side processing errors |

## Error Handling

The API uses a consistent error response format with descriptive error messages and specific flags to indicate the type of failure:

- **VIN Detection Errors**: Use `vin_detected`, `vin_not_present`, and `vin_blurry` flags
- **File Validation Errors**: Standard error format with descriptive messages
- **Server Errors**: Generic error message to avoid exposing internal details

## Image Processing Workflow

1. **File Validation**: Verify uploaded file is an image
2. **Image Preprocessing**: Convert to grayscale
3. **VIN Assessment**: Analyze image for VIN presence, orientation, and quality
4. **Image Rotation**: Correct VIN orientation if needed
5. **VIN Extraction**: Use LLM service to extract VIN text
6. **VIN Decoding**: Query NHTSA API for vehicle information
7. **Response Generation**: Return structured response with results

## Rate Limiting

Currently, no rate limiting is implemented. Consider implementing rate limiting for production use.

## API Versioning

The API version is specified in the FastAPI application metadata. Future versions should maintain backward compatibility or use URL versioning (e.g., `/v1/extract-vin/`).

## Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- Other formats supported by PIL/Pillow library

## Image Quality Requirements

- VIN must be clearly visible and readable
- Image should have sufficient resolution
- VIN should be properly oriented (API can handle rotation)
- Adequate lighting and contrast for text recognition

## Security Considerations

- File uploads are validated for image content type
- No authentication currently required
- Consider implementing authentication for production deployment
- File size limits should be configured at the web server level


## Example Integration

### Python with requests

```python
import requests

def extract_vin(image_path):
    url = "http://localhost:8000/extract-vin/"
    
    with open(image_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(url, files=files)
    
    return response.json()

# Usage
result = extract_vin("vehicle_image.jpg")
if result['success'] and result['vin_detected']:
    print(f"VIN: {result['vin_data']['vin']}")
    print(f"Make: {result['vin_data']['vehicle_info']['make']}")
```

### JavaScript with fetch

```javascript
async function extractVin(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await fetch('http://localhost:8000/extract-vin/', {
        method: 'POST',
        body: formData
    });
    
    return await response.json();
}

// Usage with file input
const fileInput = document.getElementById('imageFile');
const result = await extractVin(fileInput.files[0]);
``` 