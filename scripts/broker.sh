#!/usr/bin/env bash
# Keep the network dependency, grants and lock out of the Core workspace.
set -euo pipefail
case "$#:${1-}" in
    0:|1:--local|1:--unit|1:--check|1:--bench) mode=${1-} ;;
    *) echo "usage: scripts/broker.sh [--local|--unit|--check|--bench]" >&2; exit 2 ;;
esac
root=$(cd "$(dirname "$0")/.." && pwd)
stage=$(mktemp -d)
container=
server_pid=
epmd_pid=
child=
suspended=
docker_local() {
    env -u DOCKER_HOST -u DOCKER_CONTEXT -u DOCKER_TLS -u DOCKER_TLS_VERIFY -u DOCKER_CERT_PATH \
        docker --host=unix:///var/run/docker.sock "$@"
}
broker_command() {
    if [[ $mode == --local ]]; then
        local tool=$1
        shift
        "${broker_env[@]}" "$tool" -n "$node" "$@"
    else
        docker_local exec "$container" "$@"
    fi
}
broker_signal() {
    if [[ $mode == --local ]]; then
        kill -s "$1" "$server_pid"
    else
        docker_local kill --signal="$1" "$container" >/dev/null
    fi
}
stop_child() {
    local pid=$1 i
    if kill -TERM "$pid" 2>/dev/null; then
        for ((i=0; i<100; i++)); do
            kill -0 "$pid" 2>/dev/null || break
            sleep 0.1
        done
        if (( i == 100 )); then kill -KILL "$pid" 2>/dev/null || true; fi
    fi
    wait "$pid" 2>/dev/null || true
}
cleanup() {
    local result=$?
    trap '' HUP INT TERM
    if [[ -n "$suspended" ]]; then broker_signal CONT || true; fi
    if [[ -n "$child" ]]; then stop_child "$child"; fi
    if [[ -n "$container" ]]; then docker_local stop -t 10 "$container" >/dev/null || true; fi
    if [[ -n "$server_pid" ]]; then stop_child "$server_pid"; fi
    if [[ -n "$epmd_pid" ]]; then stop_child "$epmd_pid"; fi
    rm -rf -- "$stage"
    exit "$result"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
cd "$stage"
mkdir pkg examples
cp -R "$root"/pkg/{core,rabbitmq} pkg/
if [[ $mode != --check && $mode != --bench ]]; then
    # Tests need private adapter helpers. Only the temporary test package includes them.
    cp "$root"/tests/rabbitmq/*_tests.blood pkg/rabbitmq/
fi
cp -R "$root"/examples/rabbitmq_demo examples/
cp "$root"/scripts/broker-workspace.blood.in workspace.blood
mv pkg/rabbitmq/package.lock package.lock
blood pkg fetch
cmp "$root"/pkg/rabbitmq/package.lock package.lock
blood --frozen check
blood --frozen lint pkg/rabbitmq/*.blood examples/rabbitmq_demo/*.blood
pure_count=22
if [[ $mode != --check && $mode != --bench ]]; then
    python3 "$root/scripts/blood_suite.py" --count "$pure_count" --timeout 60 vm --tag pure pkg/rabbitmq
fi
if [[ $mode == --unit ]]; then
    python3 "$root/scripts/blood_suite.py" --count "$pure_count" --timeout 60 native --tag pure pkg/rabbitmq
    exit 0
fi
blood --frozen build rabbitmq_demo.main --opt 2 -o ./demo
if [[ $mode == --check ]]; then exit 0; fi

if [[ $mode == --local ]]; then
    # The fault tests must only target our own node. Isolate configuration,
    # Erlang cookie, port mapper and storage even on hosts running RabbitMQ.
    for tool in erl epmd rabbitmq-server rabbitmq-diagnostics rabbitmqctl; do
        command -v "$tool" >/dev/null || { echo "Missing $tool on PATH for --local" >&2; exit 1; }
    done
    read -r port dist epmd_port < <(python3 - <<'PY'
import socket
ports = [socket.socket() for _ in range(3)]
for sock in ports:
    sock.bind(("127.0.0.1", 0))
print(*(sock.getsockname()[1] for sock in ports))
PY
    )
    address="127.0.0.1:$port"
    node="hemoflux_$$@localhost"
    printf 'listeners.tcp.1 = %s\ndistribution.listener.interface = 127.0.0.1\n' "$address" >rabbitmq.conf
    echo '[].' >enabled_plugins
    broker_env=(env -i PATH="$PATH" HOME="$stage" LANG=C.UTF-8
        ERL_EPMD_PORT="$epmd_port" ERL_EPMD_ADDRESS=127.0.0.1
        ERL_AFLAGS="+S 2:2 -start_epmd false -kernel inet_dist_use_interface {127,0,0,1}"
        RABBITMQ_NODENAME="$node" RABBITMQ_DIST_PORT="$dist"
        RABBITMQ_CONFIG_FILE="$stage/rabbitmq.conf" RABBITMQ_ADVANCED_CONFIG_FILE="$stage/advanced.config"
        RABBITMQ_CONF_ENV_FILE="$stage/rabbitmq-env.conf" RABBITMQ_ENABLED_PLUGINS_FILE="$stage/enabled_plugins"
        RABBITMQ_MNESIA_BASE="$stage/mnesia" RABBITMQ_LOG_BASE="$stage/log" RABBITMQ_LOGS=-
        RABBITMQ_PID_FILE="$stage/rabbit.pid" RABBITMQ_PLUGINS_EXPAND_DIR="$stage/plugins")
    "${broker_env[@]}" epmd -address 127.0.0.1 -port "$epmd_port" &
    epmd_pid=$!
    for ((i=0; i<50; i++)); do
        if "${broker_env[@]}" epmd -port "$epmd_port" -names >/dev/null 2>&1; then break; fi
        sleep 0.1
    done
    if (( i == 50 )) || ! kill -0 "$epmd_pid" 2>/dev/null; then
        echo "Private Erlang port mapper failed to start" >&2
        exit 1
    fi
    # The generic UNIX launcher execs Erlang in this mode. Verify the PID
    # before sending any STOP/CONT signals during the confirm timeout test.
    "${broker_env[@]}" RUNNING_UNDER_SYSTEMD=true rabbitmq-server >server.log 2>&1 &
    server_pid=$!
    for ((i=0; i<60; i++)); do
        if grep -Fq "Server startup complete" server.log; then break; fi
        kill -0 "$server_pid" 2>/dev/null || break
        sleep 1
    done
    if ! grep -Fq "Server startup complete" server.log || [[ ! -f rabbit.pid || $(<rabbit.pid) != "$server_pid" ]]; then
        echo "Could not verify private RabbitMQ process" >&2
        head -40 server.log >&2
        exit 1
    fi
    broker_command rabbitmq-diagnostics -q check_port_listener "$port"
    if [[ $(broker_command rabbitmqctl -q eval 'list_to_integer(os:getpid()).') != "$server_pid" ]]; then
        echo "rabbitmqctl did not reach our temporary node" >&2
        exit 1
    fi
else
    docker_local info --format 'Docker {{.ServerVersion}}'
    image=rabbitmq:4.4.2@sha256:af3a0072cf55bac9745554d5655efd2fe88ee796757977040f09b85f5f2bbf62
    container=$(docker_local run -d --rm --hostname hemoflux-test -p 127.0.0.1::5672 "$image")
    address=$(docker_local port "$container" 5672/tcp)
    [[ "$address" =~ ^127\.0\.0\.1:[0-9]+$ ]]
    for ((i=0; i<60; i++)); do
        if docker_local logs "$container" 2>&1 | grep -F "Server startup complete" > /dev/null; then break; fi
        docker_local inspect "$container" >/dev/null
        sleep 1
    done
    broker_command rabbitmq-diagnostics -q check_port_listener 5672
fi
export HEMOFLUX_AMQP_URL="amqp://$address"

if [[ $mode == --bench ]]; then
    python3 "$root/scripts/broker-measure.py"
    exit 0
fi
# Compare the effective broker ceiling with the client used by the tests.
size=$(broker_command rabbitmqctl -q eval 'application:get_env(rabbit, max_message_size).')
if [[ ! $size =~ ^\{ok,([0-9]+)\}$ ]]; then
    echo "Unexpected RabbitMQ max_message_size: $size" >&2
    exit 1
fi
export HEMOFLUX_BROKER_MAX_BYTES=${BASH_REMATCH[1]}
echo "Broker max_message_size=$HEMOFLUX_BROKER_MAX_BYTES"
python3 "$root/scripts/blood_suite.py" --count 47 --timeout 60 native pkg/rabbitmq

# Check the actual queue type and durability on this broker. The healthy retry
# destination retains two failures. Recreating the missing DLQ recovers none.
check_dead_letters() {
    broker_command rabbitmqctl -q --no-table-headers list_queues \
        name type durable messages_ready messages_unacknowledged arguments |
        awk '
            BEGIN {
                ready["hemoflux.q.retry"] = ready["hemoflux.q.audit_dlx"] = 0
                ready["hemoflux.dead.retry"] = 2
                ready["hemoflux.dead.audit_dlx"] = 0
                ready["hemoflux.q.unicode"] = 0
                ready["hemoflux.dead.unicode"] = 2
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
broker_command rabbitmqctl -q close_all_connections 'Hemoflux recovery test'
finish_child reconnect
grep -q 'generation=2 redelivered=true Disposition.Acked' reconnect.log
[[ $(grep -c 'handling order-reconnect' reconnect.log) == 2 ]]

# Suspend this disposable broker's Erlang VM after opening the channel.
# An unknown outcome may have reached a queue. Never automatically resend.
start_waiting timeout 'window open'
suspended=1
broker_signal STOP
sleep 4
broker_signal CONT
suspended=
finish_child timeout
grep -q 'Confirmation.Unknown' timeout.log
# On this stalled server the timed-out write really did reach the queue.
# One delivery, no implicit resend, no leaked older orders or unacked work.
./demo consume | tee uncertain
grep -q 'handling order-uncertain for billing, attempt 1' uncertain
broker_command rabbitmqctl -q --no-table-headers list_queues name messages_ready messages_unacknowledged \
    | awk '$1 == "hemoflux.q.billing" && $2 == "0" && $3 == "0" { ok = 1 } END { exit !ok }'
check_dead_letters
echo 'RabbitMQ integration and process checks passed'
