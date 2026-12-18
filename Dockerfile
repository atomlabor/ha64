# Standalone image for Home Assistant Container/Core installs (no app store).
# Home Assistant OS/Supervised: install HA64 as app instead, see README.
FROM python:3.12-alpine
RUN apk add --no-cache tzdata
COPY ha64/app /app
ENV HA64_DATA=/data PORT=8064 SETUP_PORT=8099
VOLUME /data
EXPOSE 8064 8099
CMD ["python3", "-u", "/app/server.py"]
