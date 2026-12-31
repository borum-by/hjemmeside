FROM alpine:3

RUN apk upgrade --no-cache && \
    apk add --no-cache hugo git python3 "sqlite-libs>=3.54.1-r2"

RUN adduser -D -u 10001 app && \
    mkdir -p /repo /var/www/hugo-public && \
    chown app:app /repo /var/www/hugo-public

WORKDIR /app
COPY webhook-listener.py .
COPY build.sh .
RUN chmod +x build.sh

USER app

CMD ["python3", "-u", "webhook-listener.py"]
