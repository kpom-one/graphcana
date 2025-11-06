# Graphcana - Multi-stage Docker build
# Stage 1: Build frontend
FROM node:20-alpine AS frontend-builder

WORKDIR /app/lenses
COPY lenses/package*.json ./
RUN npm ci --only=production
COPY lenses/ ./
RUN npm run build

# Stage 2: Production runtime
FROM python:3.13-slim

WORKDIR /app

# Install production dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# Copy backend code
COPY rules_engine/ ./rules_engine/
COPY game_state/ ./game_state/
COPY log_parser/ ./log_parser/
COPY server/ ./server/
COPY data/ ./data/
COPY constants.py ./
COPY run.py ./

# Copy built frontend from stage 1
COPY --from=frontend-builder /app/lenses/dist ./lenses/dist

# Create directory for database and backups
RUN mkdir -p data backups && \
    chmod 755 data backups

# Initialize database on first run
RUN python -c "from server.database import init_db; init_db()"

# Expose port
EXPOSE 8008

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8008/decks').read()" || exit 1

# Run with gunicorn for production
CMD ["gunicorn", "--bind", "0.0.0.0:8008", "--workers", "2", "--timeout", "60", "run:app"]
