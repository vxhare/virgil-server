# Virgil Server

Central configuration and update server for the Virgil Voice Agent.

## Features

- **Config Distribution**: Securely distribute API keys to clients
- **OTA Updates**: Push updates to all installed clients
- **Device Registry**: Track registered installations
- **Telemetry**: Anonymous usage analytics (opt-in)
- **Error Reporting**: Collect crash reports for debugging
- **Admin API**: Management endpoints with API key auth

## Quick Start

### Local Development

```bash
# Clone and setup
cd virgil-server
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your API keys

# Run
python main.py
```

Server runs at http://localhost:8000

### Docker

```bash
# Set environment variables
export AZURE_SPEECH_KEY=your-key
export ANTHROPIC_API_KEY=your-key
export SECRET_KEY=random-secret
export ADMIN_API_KEY=your-admin-key

# Run with docker-compose
docker-compose up -d
```

## API Endpoints

### Public (Client-facing)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/config` | GET | Get API keys and settings |
| `/v1/updates/check` | GET | Check for available updates |
| `/v1/devices/register` | POST | Register a new device |
| `/v1/devices/heartbeat` | POST | Report device online status |
| `/v1/telemetry` | POST | Send anonymous telemetry |
| `/v1/errors` | POST | Report errors/crashes |

### Admin (Requires X-Admin-Key header)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/admin/stats` | GET | Server statistics |
| `/v1/admin/devices` | GET | List registered devices |
| `/v1/admin/devices/{id}/config` | PUT | Set device-specific config |
| `/v1/admin/errors` | GET | List error reports |
| `/v1/admin/errors/{id}/resolve` | POST | Mark error as resolved |
| `/v1/admin/telemetry/summary` | GET | Telemetry event summary |

## Configuration

Environment variables (via `.env` file):

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite+aiosqlite:///./virgil.db` |
| `SECRET_KEY` | Server secret for signing | (required) |
| `ADMIN_API_KEY` | Admin API authentication | (required) |
| `AZURE_SPEECH_KEY` | Azure Speech API key | (required for clients) |
| `AZURE_SPEECH_REGION` | Azure region | `eastus` |
| `ANTHROPIC_API_KEY` | Anthropic API key | (required for clients) |
| `LATEST_VERSION` | Current release version | `0.1.0` |
| `UPDATE_DOWNLOAD_URL` | URL to download updates | |
| `UPDATE_REQUIRED` | Force update on clients | `false` |

## Admin CLI

```bash
# Set credentials
export VIRGIL_SERVER=http://localhost:8000
export VIRGIL_ADMIN_KEY=your-admin-key

# Commands
python cli.py stats              # Server statistics
python cli.py devices            # List devices
python cli.py devices --active   # Active devices only
python cli.py errors             # Unresolved errors
python cli.py resolve 123        # Resolve error #123
python cli.py telemetry          # Event summary
```

## Deployment

### Railway / Render / Fly.io

1. Push to GitHub
2. Connect repo to platform
3. Set environment variables
4. Deploy

### AWS / GCP / Azure

Use the provided `Dockerfile`:

```bash
docker build -t virgil-server .
docker run -p 8000:8000 --env-file .env virgil-server
```

### Production Checklist

- [ ] Set strong `SECRET_KEY` and `ADMIN_API_KEY`
- [ ] Use PostgreSQL instead of SQLite
- [ ] Set up HTTPS (reverse proxy or cloud provider)
- [ ] Configure backup for database
- [ ] Set up monitoring/alerting

## Security Notes

- API keys are only distributed to registered devices
- Admin endpoints require `X-Admin-Key` header
- Device IDs are hashed (no PII stored)
- Rate limiting prevents abuse (60 req/min per device)

## License

MIT
