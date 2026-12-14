#!/usr/bin/env bash
set -u

TARGET_URL="${TARGET_URL:-http://node02/}"
CHECK_INTERVAL=5

: "${EDA_EVENT_URL:?Set the generated EDA Event Stream URL}"
: "${EDA_USERNAME:?Set the Basic Event Stream username}"
: "${EDA_PASSWORD:?Set the Basic Event Stream password}"

if [[ "$EDA_EVENT_URL" != https://* ]]; then
    echo "EDA_EVENT_URL must use HTTPS." >&2
    exit 1
fi

failures=0
alert_sent=false

trap 'echo; echo "Monitor stopped."; exit 0' INT TERM

echo "Monitoring $TARGET_URL every ${CHECK_INTERVAL}s"

while true; do
    http_code=$(curl --silent --output /dev/null \
        --noproxy '*' --max-time 3 --write-out '%{http_code}' \
        "$TARGET_URL") || http_code=000

    if [[ "$http_code" == 200 ]]; then
        echo "$(date -Is) - node02 HEALTHY (HTTP 200)"
        failures=0
        alert_sent=false
    else
        failures=$((failures + 1))
        echo "$(date -Is) - node02 UNHEALTHY (HTTP $http_code)"

        if [[ "$failures" -ge 2 && "$alert_sent" == false ]]; then
            echo "Sending outage event to EDA..."

            event_code=$(curl --silent --show-error \
                --output /dev/null --write-out '%{http_code}' \
                --max-time 10 --user "$EDA_USERNAME:$EDA_PASSWORD" \
                --header 'Content-Type: application/json' \
                --request POST "$EDA_EVENT_URL" \
                --data '{"application":"httpd","hostname":"node02","status":"down"}') || event_code=000

            if [[ "$event_code" == 2[0-9][0-9] ]]; then
                alert_sent=true
                echo "Event accepted by EDA (HTTP $event_code)."
            else
                echo "Event delivery failed (HTTP $event_code). Will retry." >&2
            fi
        fi
    fi

    sleep "$CHECK_INTERVAL"
done
