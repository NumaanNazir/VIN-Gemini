# VIN Extractor API

A FastAPI-based REST API service that extracts Vehicle Identification Numbers (VINs) from vehicle images using advanced OCR and AI technologies, then decodes comprehensive vehicle information using the NHTSA API.

## 🚀 Features

- **AI-Powered VIN Extraction**: Uses EasyOCR and Google Gemini AI for accurate VIN detection from images
- **Intelligent Image Processing**: Automatic image orientation correction and quality assessment
- **Comprehensive Vehicle Decoding**: Fetches detailed vehicle information from NHTSA API
- **Robust Error Handling**: Clear error messages and status flags for different failure scenarios
- **Secure Authentication**: Token-based authentication for API access control
- **Production Ready**: Built with FastAPI for high performance and automatic API documentation

## 🛠️ Technology Stack

- **FastAPI**: Modern, fast web framework for building APIs with Python
- **EasyOCR**: Optical Character Recognition for text extraction from images
- **Google Gemini AI**: Advanced AI for intelligent VIN detection and validation
- **Pillow (PIL)**: Image processing and manipulation
- **NHTSA API**: Vehicle information decoding service
- **Uvicorn**: ASGI server for production deployment

## 📋 Prerequisites

- Python 3.11 or higher
- Google Gemini AI API key
- Internet connection (for NHTSA API calls)

## ⚡ Quick Start

### Installation

#### Option 1: Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd VIN-Analyzer
   ```

2. **Set up environment variables**
   Create a `.env` file in the project root:
   ```env
   API_HOST=0.0.0.0
   API_PORT=8000
   AUTH_TOKEN=your_secret_auth_token_here
   GOOGLE_API_KEY=your_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

3. **Run with Docker Compose**
   ```bash
   docker-compose up --build
   ```
   
   The API will be available at `http://localhost:8000`

#### Option 2: Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd VIN-Analyzer
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Or using uv (recommended):
   ```bash
   uv sync
   ```

3. **Set up environment variables**
   Create a `.env` file in the project root:
   ```env
   API_HOST=localhost
   API_PORT=8000
   AUTH_TOKEN=your_secret_auth_token_here
   GOOGLE_API_KEY=your_gemini_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```
   
   **Important**: Replace the placeholder values with your actual API keys and secure tokens.

4. **Run the API server**
   ```bash
   python app.py
   ```
   
   The API will be available at `http://localhost:8000`

### Docker Deployment

```bash
docker build -t vin-extractor-api .
docker run -p 8000:8000 --env-file .env vin-extractor-api
```

## 🔐 Authentication

This API uses Bearer token authentication. All protected endpoints require a valid authentication token in the Authorization header.

### Setting up Authentication

1. **Set your token in the `.env` file:**
   ```env
   AUTH_TOKEN=your_secret_auth_token_here
   ```

2. **Include the token in API requests:**
   ```bash
   -H "Authorization: Bearer your_auth_token_here"
   ```

### Authentication Errors

- **403 Forbidden**: Returned when no authentication token is provided
  ```json
  {
    "success": false,
    "vin_data": null,
    "error": "Not authenticated"
  }
  ```

- **401 Unauthorized**: Returned when the token is invalid or wrong
  ```json
  {
    "success": false,
    "vin_data": null,
    "error": "Invalid authentication token"
  }
  ```

### Public Endpoints

The following endpoints do NOT require authentication:
- `GET /health` - Health check endpoint

## 📖 API Usage

### Extract VIN from Image

**Endpoint:** `POST /extract-vin/`

**Authentication:** Bearer token required in Authorization header

```bash
curl -X POST "http://localhost:8000/extract-vin/" \
  -H "accept: application/json" \
  -H "Authorization: Bearer your_auth_token_here" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@vehicle_image.jpg"
```

**Successful Response:**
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
      "fuel_type_primary": "Diesel",
      "plant_city": "CLEVELAND",
      "plant_state": "NORTH CAROLINA",
      "plant_country": "UNITED STATES (USA)"
    }
  }
}
```

### Health Check

**Endpoint:** `GET /health`

```bash
curl -X GET "http://localhost:8000/health"
```

**Response:**
```json
{
  "success": true,
  "status": "healthy"
}
```

### API Documentation

Interactive API documentation is automatically available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 🏗️ Project Structure

```
QC/
├── app.py                          # Main FastAPI application
├── models/                         # Data models and schemas
│   ├── api_models.py              # API response models
│   ├── vin_models.py              # VIN and vehicle data models
│   └── request_models.py          # Request models
├── services/                       # Business logic services
│   ├── llm_service.py             # AI/LLM integration service
│   ├── vin_service.py             # VIN decoding service
│   └── vin_assessment_service.py  # Image assessment service
├── requirements.txt                # Python dependencies
├── pyproject.toml                 # Project configuration
├── Dockerfile                     # Docker configuration
└── API_INTERFACE_SPECIFICATION.md # Detailed API documentation
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `API_HOST` | Server host address | `localhost` |
| `API_PORT` | Server port | `8000` |
| `GOOGLE_API_KEY` | Google Gemini AI API key | Required |

### Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- Other formats supported by Pillow library

### Image Quality Requirements

- VIN must be clearly visible and readable
- Sufficient image resolution
- Adequate lighting and contrast
- API automatically handles image rotation

## 🎯 Processing Workflow

1. **File Validation**: Verify uploaded file is a valid image
2. **Image Preprocessing**: Convert to grayscale for optimal OCR
3. **VIN Assessment**: AI-powered analysis of VIN presence, orientation, and quality
4. **Image Correction**: Automatic rotation to optimize VIN readability
5. **VIN Extraction**: Advanced AI extraction using Google Gemini
6. **VIN Validation**: Format validation and checksumming
7. **Vehicle Decoding**: NHTSA API integration for comprehensive vehicle data
8. **Response Generation**: Structured JSON response with detailed information

## 📊 Response Status Flags

The API provides detailed status flags to help clients understand the processing result:

- `success`: Overall request success status
- `vin_detected`: Whether a VIN was successfully extracted
- `vin_not_present`: Whether the image contains no VIN
- `vin_blurry`: Whether the VIN exists but is too blurry to read

## 🐛 Error Handling

The API provides comprehensive error handling with descriptive messages:

- **400 Bad Request**: Client errors (no VIN, blurry image, invalid file)
- **500 Internal Server Error**: Server-side processing errors

## 🚀 Production Deployment

### Performance Considerations

- Use multiple worker processes with Gunicorn
- Implement rate limiting
- Configure proper logging
- Set up health monitoring

### Security Recommendations

- Add authentication/authorization
- Implement file size limits
- Use HTTPS in production
- Regular security updates

### Example Production Setup

```bash
gunicorn app:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 🔍 Monitoring and Logging

The application includes comprehensive logging for:
- Request processing times
- VIN extraction results
- Error conditions
- Performance metrics

Logs are structured and include timestamps, levels, and contextual information for effective monitoring.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the API documentation at `/docs`
2. Review the error response messages
3. Check the application logs
4. Create an issue in the repository

## 🔄 Version History

- **v1.0.0**: Initial release with VIN extraction and vehicle decoding capabilities 