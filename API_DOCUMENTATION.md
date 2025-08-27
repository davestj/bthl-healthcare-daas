# BTHL Healthcare DaaS - API Documentation v2.0

## Overview

The BTHL Healthcare DaaS platform provides a comprehensive REST API for managing healthcare data processing, monitoring, and administration. All API endpoints support both HTTP and HTTPS protocols with JWT authentication.

## Base URLs

- **Development**: `http://localhost:8266/api`
- **Production**: `https://bthl-healthcare-daas.com/api`
- **WebSocket**: `wss://bthl-healthcare-daas.com/socket.io`

## Authentication

### JWT Token Authentication

All API endpoints (except `/api/auth/token`) require JWT authentication.

#### Get Authentication Token

```http
POST /api/auth/token
Content-Type: application/json

{
  "username": "admin",
  "password": "bthl_admin_2024"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 86400
}
```

**Usage:**
```http
Authorization: Bearer <access_token>
```

### API Key Authentication (Alternative)

```http
X-API-Key: your-api-key-here
```

## Core Endpoints

### 1. System Statistics

#### Get Current Statistics

```http
GET /api/stats
Authorization: Bearer <token>
```

**Response:**
```json
{
  "metrics": {
    "files_processed": 1247,
    "records_imported": 16211,
    "queue_size": 3,
    "error_rate": 0.02,
    "active_connections": 5
  },
  "services": {
    "ingestion": true,
    "import": true,
    "analytics": false,
    "monitoring": true
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "uptime": "24h 13m",
  "database": {
    "record_count": 16211,
    "size_gb": 2.4,
    "connections": 8
  }
}
```

#### Get Historical Statistics

```http
GET /api/stats/history?start=2024-01-01&end=2024-01-15&interval=hourly
Authorization: Bearer <token>
```

**Query Parameters:**
- `start`: ISO 8601 date string
- `end`: ISO 8601 date string
- `interval`: `minutely`, `hourly`, `daily`, `weekly`, `monthly`

### 2. File Processing

#### Submit File for Processing

```http
POST /api/files/process
Authorization: Bearer <token>
Content-Type: multipart/form-data

file: <binary>
priority: high|normal|low
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "estimated_completion": "2024-01-15T10:35:00Z",
  "queue_position": 3
}
```

#### Get Processing Status

```http
GET /api/files/status/{job_id}
Authorization: Bearer <token>
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "invoice_batch_001.xlsx",
  "status": "processing",
  "progress": 65,
  "records_processed": 845,
  "started_at": "2024-01-15T10:30:00Z",
  "estimated_completion": "2024-01-15T10:35:00Z",
  "errors": []
}
```

#### List Processing Jobs

```http
GET /api/jobs?status=all&limit=100&offset=0
Authorization: Bearer <token>
```

**Query Parameters:**
- `status`: `all`, `pending`, `processing`, `completed`, `failed`
- `limit`: Number of results (max 1000)
- `offset`: Pagination offset
- `sort`: `created_at`, `completed_at`, `filename`
- `order`: `asc`, `desc`

### 3. Service Management

#### Get Service Status

```http
GET /api/services
Authorization: Bearer <token>
```

**Response:**
```json
{
  "services": [
    {
      "name": "ingestion",
      "status": "running",
      "uptime": "2h 45m",
      "health": "healthy",
      "metrics": {
        "files_processed": 23,
        "last_activity": "2024-01-15T10:28:00Z"
      }
    },
    {
      "name": "import",
      "status": "running",
      "health": "healthy"
    }
  ]
}
```

#### Control Service

```http
POST /api/services/{service_name}/control
Authorization: Bearer <token>
Content-Type: application/json

{
  "action": "start|stop|restart",
  "force": false
}
```

**Response:**
```json
{
  "success": true,
  "service": "ingestion",
  "action": "restart",
  "new_status": "running",
  "message": "Service restarted successfully"
}
```

### 4. Data Management

#### Query Healthcare Data

```http
POST /api/data/query
Authorization: Bearer <token>
Content-Type: application/json

{
  "query": "SELECT * FROM bthl_healthcare_data WHERE invoice_date >= '2024-01-01' LIMIT 100",
  "format": "json|csv|excel"
}
```

**Response:**
```json
{
  "results": [...],
  "row_count": 100,
  "execution_time": 0.045,
  "query_id": "q_123456"
}
```

#### Export Data

```http
POST /api/data/export
Authorization: Bearer <token>
Content-Type: application/json

{
  "filters": {
    "date_range": {
      "start": "2024-01-01",
      "end": "2024-01-31"
    },
    "insurance_plan": ["BTHL Premium Plus"],
    "status": ["PAID", "APPROVED"]
  },
  "format": "excel",
  "columns": ["invoice_number", "patient_name", "charge_amount"],
  "email_to": "admin@bthlcorp.com"
}
```

**Response:**
```json
{
  "export_id": "exp_789012",
  "status": "processing",
  "download_url": null,
  "estimated_completion": "2024-01-15T10:40:00Z"
}
```

#### Get Export Status

```http
GET /api/data/export/{export_id}
Authorization: Bearer <token>
```

### 5. User Management

#### List Users

```http
GET /api/users
Authorization: Bearer <token>
```

**Response:**
```json
{
  "users": [
    {
      "id": 1,
      "username": "admin",
      "email": "admin@bthlcorp.com",
      "role": "admin",
      "last_login": "2024-01-15T09:00:00Z",
      "created_at": "2024-01-01T00:00:00Z",
      "active": true
    }
  ],
  "total": 12,
  "page": 1,
  "per_page": 20
}
```

#### Create User

```http
POST /api/users
Authorization: Bearer <token>
Content-Type: application/json

{
  "username": "john.doe",
  "email": "john.doe@bthlcorp.com",
  "password": "SecurePassword123!",
  "role": "user",
  "permissions": ["read", "write"]
}
```

#### Update User

```http
PUT /api/users/{user_id}
Authorization: Bearer <token>
Content-Type: application/json

{
  "email": "new.email@bthlcorp.com",
  "role": "admin",
  "active": true
}
```

#### Delete User

```http
DELETE /api/users/{user_id}
Authorization: Bearer <token>
```

### 6. Health Checks

#### System Health

```http
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "components": {
    "database": {
      "status": "healthy",
      "response_time": 0.012,
      "connections": 8
    },
    "redis": {
      "status": "healthy",
      "response_time": 0.001,
      "memory_usage": "124MB"
    },
    "disk": {
      "status": "healthy",
      "usage_percent": 45.2,
      "free_gb": 127.8
    },
    "memory": {
      "status": "healthy",
      "usage_percent": 62.3
    }
  }
}
```

#### Detailed Health Check

```http
GET /api/health/detailed
Authorization: Bearer <token>
```

### 7. Analytics

#### Get Processing Analytics

```http
GET /api/analytics/processing?period=7d
Authorization: Bearer <token>
```

**Response:**
```json
{
  "period": "7d",
  "total_files": 168,
  "total_records": 2184,
  "average_processing_time": 45.2,
  "success_rate": 98.2,
  "top_errors": [
    {
      "error": "Invalid date format",
      "count": 3
    }
  ],
  "daily_breakdown": [...]
}
```

#### Get Revenue Analytics

```http
GET /api/analytics/revenue?group_by=insurance_plan&period=month
Authorization: Bearer <token>
```

### 8. Audit Logs

#### Get Audit Logs

```http
GET /api/audit?start=2024-01-01&end=2024-01-15&user_id=1
Authorization: Bearer <token>
```

**Response:**
```json
{
  "logs": [
    {
      "id": 12345,
      "user_id": 1,
      "username": "admin",
      "action": "file_processed",
      "details": "Processed invoice_batch_001.xlsx",
      "ip_address": "192.168.1.100",
      "timestamp": "2024-01-15T10:25:00Z"
    }
  ],
  "total": 523,
  "page": 1
}
```

## WebSocket Events

### Connection

```javascript
const socket = io('wss://bthl-healthcare-daas.com', {
  auth: {
    token: 'your-jwt-token'
  }
});

socket.on('connect', () => {
  console.log('Connected to BTHL DaaS');
});
```

### Real-time Events

#### Statistics Update
```javascript
socket.on('stats_update', (data) => {
  // {
  //   files_processed: 1247,
  //   records_imported: 16211,
  //   queue_size: 3,
  //   error_rate: 0.02
  // }
});
```

#### Activity Feed
```javascript
socket.on('activity_update', (data) => {
  // {
  //   timestamp: '2024-01-15T10:30:00Z',
  //   action: 'file_processed',
  //   description: 'Processed invoice_batch_001.xlsx',
  //   user: 'system'
  // }
});
```

#### Processing Updates
```javascript
socket.on('processing_update', (data) => {
  // {
  //   job_id: '550e8400-e29b-41d4-a716-446655440000',
  //   progress: 65,
  //   status: 'processing'
  // }
});
```

#### Error Notifications
```javascript
socket.on('error_notification', (data) => {
  // {
  //   severity: 'warning',
  //   message: 'Processing queue backing up',
  //   details: {...}
  // }
});
```

### Emit Events

```javascript
// Request statistics
socket.emit('request_stats');

// Subscribe to job updates
socket.emit('subscribe_job', { job_id: '550e8400...' });

// Unsubscribe from job updates
socket.emit('unsubscribe_job', { job_id: '550e8400...' });
```

## Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input parameters",
    "details": {
      "field": "email",
      "reason": "Invalid email format"
    }
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "req_abc123"
}
```

### Error Codes

| Code | HTTP Status | Description |
|------|------------|-------------|
| `UNAUTHORIZED` | 401 | Missing or invalid authentication |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `VALIDATION_ERROR` | 400 | Invalid input parameters |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Internal server error |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable |

## Rate Limiting

- **Default**: 200 requests per hour
- **Authenticated**: 1000 requests per hour
- **Admin**: Unlimited

Rate limit headers:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 950
X-RateLimit-Reset: 1642248000
```

## Pagination

Standard pagination parameters:
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 20, max: 100)
- `sort`: Sort field
- `order`: Sort order (`asc` or `desc`)

Response includes:
```json
{
  "data": [...],
  "pagination": {
    "total": 523,
    "page": 1,
    "per_page": 20,
    "total_pages": 27,
    "has_next": true,
    "has_prev": false
  }
}
```

## SDK Examples

### Python

```python
import requests

class BTHLClient:
    def __init__(self, base_url, username, password):
        self.base_url = base_url
        self.token = self._authenticate(username, password)
    
    def _authenticate(self, username, password):
        response = requests.post(
            f"{self.base_url}/api/auth/token",
            json={"username": username, "password": password}
        )
        return response.json()["access_token"]
    
    def get_stats(self):
        headers = {"Authorization": f"Bearer {self.token}"}
        response = requests.get(f"{self.base_url}/api/stats", headers=headers)
        return response.json()

# Usage
client = BTHLClient("https://bthl-healthcare-daas.com", "admin", "password")
stats = client.get_stats()
```

### JavaScript

```javascript
class BTHLClient {
  constructor(baseUrl, username, password) {
    this.baseUrl = baseUrl;
    this.authenticate(username, password);
  }
  
  async authenticate(username, password) {
    const response = await fetch(`${this.baseUrl}/api/auth/token`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({username, password})
    });
    const data = await response.json();
    this.token = data.access_token;
  }
  
  async getStats() {
    const response = await fetch(`${this.baseUrl}/api/stats`, {
      headers: {'Authorization': `Bearer ${this.token}`}
    });
    return response.json();
  }
}
```

### cURL

```bash
# Get token
TOKEN=$(curl -X POST https://bthl-healthcare-daas.com/api/auth/token \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"bthl_admin_2024"}' \
  | jq -r '.access_token')

# Get stats
curl -X GET https://bthl-healthcare-daas.com/api/stats \
  -H "Authorization: Bearer $TOKEN"
```

## Webhooks

Configure webhooks to receive real-time notifications:

### Configure Webhook

```http
POST /api/webhooks
Authorization: Bearer <token>
Content-Type: application/json

{
  "url": "https://your-server.com/webhook",
  "events": ["file_processed", "error_occurred"],
  "secret": "your-webhook-secret"
}
```

### Webhook Payload

```json
{
  "event": "file_processed",
  "timestamp": "2024-01-15T10:30:00Z",
  "data": {
    "job_id": "550e8400-e29b-41d4-a716-446655440000",
    "filename": "invoice_batch_001.xlsx",
    "records": 130,
    "status": "success"
  },
  "signature": "sha256=..."
}
```

## Testing

### Postman Collection

Import the Postman collection from: `/docs/bthl-healthcare-daas.postman_collection.json`

### Test Endpoints

```bash
# Health check (no auth required)
curl https://bthl-healthcare-daas.com/api/health

# Test with API key
curl -H "X-API-Key: test-api-key" \
  https://bthl-healthcare-daas.com/api/stats
```

## Support

- **Documentation**: https://docs.bthl-healthcare-daas.com
- **API Status**: https://status.bthl-healthcare-daas.com
- **Support Email**: api-support@bthlcorp.com
- **Developer Forum**: https://forum.bthl-healthcare-daas.com

---

**Version**: 2.0.0  
**Last Updated**: January 2024
