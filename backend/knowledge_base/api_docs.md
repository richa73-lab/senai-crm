# API Documentation

## Rate Limits
- Starter: 100 requests/minute
- Standard: 500 requests/minute
- Pro: 1000 requests/minute
- Enterprise: custom, negotiated separately (up to 10000 requests/minute)

## API v1 Deprecation
API v1 will be sunset on December 31 2023.
All integrations must migrate to v2 before this date.

## v2 Breaking Changes
- New auth header required: X-Workspace-ID must be included in all requests
- Responses are now paginated by default
- Webhook signature validation now mandatory
- New base URL: api.platform.com/v2/

## Migration Guide
1. Add X-Workspace-ID header to all requests
2. Update base URL to v2
3. Handle paginated responses
4. Implement webhook signature validation using HMAC-SHA256