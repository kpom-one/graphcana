# Graphcana Deployment Guide

## Quick Start with Docker

### Prerequisites
- Docker and Docker Compose installed
- Git
- `htpasswd` utility (comes with Apache, or `brew install httpd` on Mac)

### Deploy to New Environment

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd graphcana
   ```

2. **Create user accounts** (do this before first run)
   ```bash
   # Create first user (creates new .htpasswd file)
   htpasswd -c .htpasswd username1

   # Add additional users (note: no -c flag after first user)
   htpasswd .htpasswd username2
   htpasswd .htpasswd username3
   htpasswd .htpasswd username4
   ```

   You'll be prompted to enter a password for each user.

3. **Build and run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

4. **Access the application**
   - Open browser: http://localhost (or http://your-server-ip)
   - You'll be prompted for username/password
   - Games lens: http://localhost/games
   - Decks lens: http://localhost/decks

### Adding/Removing Users

**Add a new user:**
```bash
htpasswd .htpasswd newusername
docker-compose restart nginx
```

**Change a user's password:**
```bash
htpasswd .htpasswd existingusername
docker-compose restart nginx
```

**Remove a user:**
```bash
htpasswd -D .htpasswd username
docker-compose restart nginx
```

**List users:**
```bash
cut -d: -f1 .htpasswd
```

### Managing the Deployment

**View logs:**
```bash
docker-compose logs -f
```

**Stop the service:**
```bash
docker-compose down
```

**Restart after code changes:**
```bash
docker-compose up -d --build
```

**Backup database:**
```bash
docker-compose exec graphcana python -c "from server.database import get_db_stats; print(get_db_stats())"
# Or use the justfile (if you have just installed):
just db-backup
```

### Data Persistence

The following directories are mounted as volumes and persist across container restarts:
- `./data` - SQLite database and deck files
- `./backups` - Database backups

**Important:** The database is NOT committed to git. To migrate an existing database:
1. Copy your `data/graphcana.db` file to the new environment
2. Place it in the `data/` directory before running docker-compose

---

## Alternative: Local Development Setup

If you prefer running without Docker:

### Prerequisites
- Python 3.13+
- Node.js 20+
- just (optional, but recommended)

### Setup

1. **Install dependencies**
   ```bash
   just setup
   # Or manually:
   python -m venv .venv
   .venv/bin/pip install -r requirements.txt
   cd lenses && npm install
   ```

2. **Migrate data to database** (first time only)
   ```bash
   just db-migrate
   ```

3. **Build frontend**
   ```bash
   just build
   ```

4. **Run the server**
   ```bash
   just run
   ```

### Development Commands

See `justfile` for all available commands:
```bash
just --list
```

Common commands:
- `just run` - Run production server
- `just dev` - Run with auto-reload
- `just dev-frontend` - Build frontend in watch mode
- `just test` - Run tests
- `just db-backup` - Backup database
- `just db-stats` - Show database statistics

---

## Production Considerations

### Security
- The application currently has no authentication
- Suitable for trusted networks or behind a reverse proxy with auth
- Consider adding HTTP basic auth or OAuth if exposing publicly

### Performance
- SQLite is suitable for small teams (2-10 concurrent users)
- For larger deployments, consider migrating to PostgreSQL
- Current setup uses 2 gunicorn workers (adjust in Dockerfile if needed)

### Backups
- Database backups are stored in `backups/` directory
- Consider setting up automated backups (cron, systemd timer, etc.)
- Example cron job (daily at 2 AM):
  ```
  0 2 * * * cd /path/to/graphcana && docker-compose exec graphcana python -c "from server.database import init_db; init_db()" && just db-backup
  ```

### Monitoring
- Health check endpoint: http://localhost:8008/decks (returns 200 if healthy)
- Docker health checks run every 30 seconds
- Check logs: `docker-compose logs -f`

---

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs

# Rebuild from scratch
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Database issues
```bash
# Check database stats
docker-compose exec graphcana python -c "from server.database import get_db_stats; print(get_db_stats())"

# Reset database (WARNING: deletes all data)
just db-reset
```

### Port 8008 already in use
Edit `docker-compose.yml` and change the port mapping:
```yaml
ports:
  - "8009:8008"  # Host port 8009 → Container port 8008
```
