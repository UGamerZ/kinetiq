#!/usr/bin/env bash
# Keep the network dependency, grants and lock out of the Core workspace.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(mktemp -d)
container=
child=
suspended=
docker_local() {
    env -u DOCKER_HOST -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY -u DOCKER_CERT_PATH \
        docker --host=unix:///var/run/docker.sock "$@"
}
cleanup() {
    if [[ -n "$child" ]]; then kill "$child" 2>/dev/null || true; fi
    if [[ -n "$suspended" ]]; then docker_local kill --signal=CONT "$container" >/dev/null || true; fi
    if [[ -n "$container" ]]; then docker_local stop -t 10 "$container" >/dev/null || true; fi
    rm -rf -- "$stage"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cd "$stage"
mkdir pkg examples
cp -R "$root"/pkg/{core,rabbitmq} pkg/
cp -R "$root"/examples/rabbitmq_demo examples/
cp "$root"/scripts/broker-workspace.blood.in workspace.blood
mv pkg/rabbitmq/package.lock package.lock
blood pkg fetch
cmp "$root"/pkg/rabbitmq/package.lock package.lock
blood --frozen check
blood --frozen lint pkg/rabbitmq/*.blood examples/rabbitmq_demo/*.blood
blood --frozen build rabbitmq_demo.main --opt 2 -o ./demo
if [[ ${1:-} == --check ]]; then exit 0; fi

docker_local info --format 'Docker {{.ServerVersion}}'
image=rabbitmq:4.4.2@sha256:af3a0072cf55bac9745554d5655efd2fe88ee796757977040f09b85f5f2bbf62
container=$(docker_local run -d --rm --hostname kinetiq-test -p 127.0.0.1::5672 "$image")
address=$(docker_local port "$container" 5672/tcp)
[[ "$address" =~ ^127\.0\.0\.1:[0-9]+$ ]]
export KINETIQ_AMQP_URL="amqp://$address"
for ((i=0; i<60; i++)); do
    if docker_local logs "$container" 2>&1 | grep -F "Server startup complete" > /dev/null; then break; fi
    docker_local inspect "$container" >/dev/null
    sleep 1
done
docker_local exec "$container" rabbitmq-diagnostics -q check_port_listener 5672

if [[ ${1:-} == --bench ]]; then
    python3 "$root/scripts/broker-measure.py"
    exit 0
fi
# Compare the effective broker ceiling with the client used by the tests.
size=$(docker_local exec "$container" rabbitmqctl -q eval 'application:get_env(rabbit, max_message_size).')
if [[ ! $size =~ ^\{ok,([0-9]+)\}$ ]]; then
    echo "Unexpected RabbitMQ max_message_size: $size" >&2
    exit 1
fi
export KINETIQ_BROKER_MAX_BYTES=${BASH_REMATCH[1]}
echo "Broker max_message_size=$KINETIQ_BROKER_MAX_BYTES"
python3 "$root/scripts/blood_suite.py" --count 13 --timeout 60 vm --tag pure pkg/rabbitmq
python3 "$root/scripts/blood_suite.py" --count 37 --timeout 60 native pkg/rabbitmq

# Check the actual queue type and durability on this image. The healthy retry
# destination retains two failures. Recreating the missing DLQ recovers none.
check_dead_letters() {
    docker_local exec "$container" rabbitmqctl -q --no-table-headers list_queues \
        name type durable messages_ready messages_unacknowledged arguments |
        awk '
            BEGIN {
                ready["kinetiq.q.retry"] = ready["kinetiq.q.audit_dlx"] = 0
                ready["kinetiq.dead.retry"] = 2
                ready["kinetiq.dead.audit_dlx"] = 0
                ready["kinetiq.q.unicode"] = 0
                ready["kinetiq.dead.unicode"] = 2
            }
            $1 in ready {
                print
                if (NF < 5 || $2 != "classic" || $3 != "true" || $4 != ready[$1] || $5 != 0) bad = 1
                seen[$1]++
            }
            END {
                for (queue in ready) if (seen[queue] != 1) bad = 1
                exit bad
            }'
}
check_dead_letters
./demo publish order-basic
./demo consume | tee received
grep -q 'handling order-basic for billing, attempt 1' received
grep -q 'generation=1 redelivered=false Disposition.Acked' received

# The wire identity stays opaque even when unsuitable for a terminal.
./demo publish $'order-unsafe\nforged\033[2J'
./demo consume | tee escaped
grep -Fxq 'handling [redacted] for billing, attempt 1' escaped
grep -Fxq 'generation=1 redelivered=false Disposition.Acked' escaped
[[ $(wc -l <escaped) -eq 2 ]]

# Wait for the actual delivery or confirm-channel marker before fault injection.
start_waiting() {
    ./demo "$1" order-uncertain > "$1.log" 2>&1 &
    child=$!
    for ((i=0; i<150; i++)); do
        if grep -q "$2" "$1.log"; then return; fi
        if ! kill -0 "$child" 2>/dev/null; then break; fi
        sleep 0.1
    done
    cat "$1.log"
    exit 1
}
finish_child() {
    if ! wait "$child"; then cat "$1.log"; child=; exit 1; fi
    child=
    cat "$1.log"
}

./demo publish order-before-kill
start_waiting hold 'handling order-before-kill'
kill -KILL "$child"
status=0
wait "$child" 2>/dev/null || status=$?
child=
[[ "$status" == 137 ]]
./demo consume | tee redelivery
grep -q 'handling order-before-kill for billing, attempt 1' redelivery
grep -q 'redelivered=true Disposition.Acked' redelivery

./demo publish order-reconnect
start_waiting reconnect 'handling order-reconnect'
docker_local exec "$container" rabbitmqctl -q close_all_connections 'Kinetiq recovery test'
finish_child reconnect
grep -q 'generation=2 redelivered=true Disposition.Acked' reconnect.log
[[ $(grep -c 'handling order-reconnect' reconnect.log) == 2 ]]

# Suspend this disposable broker's Erlang VM after opening the channel.
# An unknown outcome may have reached a queue. Never automatically resend.
start_waiting timeout 'window open'
suspended=1
docker_local kill --signal=STOP "$container" >/dev/null
sleep 4
docker_local kill --signal=CONT "$container" >/dev/null
suspended=
finish_child timeout
grep -q 'Confirmation.Unknown' timeout.log
# On this stalled server the timed-out write really did reach the queue.
# One delivery, no implicit resend, no leaked older orders or unacked work.
./demo consume | tee uncertain
grep -q 'handling order-uncertain for billing, attempt 1' uncertain
docker_local exec "$container" rabbitmqctl -q --no-table-headers list_queues name messages_ready messages_unacknowledged \
    | awk '$1 == "kinetiq.q.billing" && $2 == "0" && $3 == "0" { ok = 1 } END { exit !ok }'
check_dead_letters
echo 'RabbitMQ integration and process checks passed'
