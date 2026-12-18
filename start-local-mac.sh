#!/bin/bash

# ============================================================================
# Fund Marketplace - Advanced Local Development Manager (Mac)
# ============================================================================
# Requires: curl, lsof, jq
# Prerequisite: middleware (MySQL, PostgreSQL, Redis, Kafka, Qdrant) must be running and
# reachable at the hosts configured in the environment (see .env.example)
# ============================================================================

# We use parallel arrays since macOS bash (v3) doesn't support associative arrays (declare -A)
SERVICE_NAMES=(
    "eureka" "config" "gateway" 
    "user" "product" 
    "asset" "order" "task" 
    "admin" "mcp" 
    "ai" "support" 
    "frontend-admin" "frontend-client"
)

# Format: "Directory|Command|Port|HealthURL"
SERVICE_CONFIGS=(
    "backend-java-service/backend-eureka-server|mvn spring-boot:run|8761|http://localhost:8761/actuator/health"
    "backend-java-service/backend-config-server|mvn spring-boot:run|8888|http://localhost:8888/actuator/health"
    "backend-java-service/backend-gateway|mvn spring-boot:run|9999|http://localhost:9999/actuator/health"
    
    "backend-java-service/backend-user-service|mvn spring-boot:run|8083|http://localhost:8083/actuator/health"
    "backend-java-service/backend-product-service|mvn spring-boot:run|8085|http://localhost:8085/actuator/health"
    
    "backend-java-service/backend-asset-service|mvn spring-boot:run|8082|http://localhost:8082/actuator/health"
    "backend-java-service/backend-order-service|mvn spring-boot:run|8084|http://localhost:8084/actuator/health"
    "backend-java-service/backend-task-service|mvn spring-boot:run|8081|http://localhost:8081/actuator/health"
    
    "backend-java-service/backend-admin-service|mvn spring-boot:run|8080|http://localhost:8080/actuator/health"
    "backend-java-service/backend-mcp-service|mvn spring-boot:run|8089|http://localhost:8089/actuator/health"
    
    "backend-ai-agent-service|uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload|8000|http://localhost:8000/docs"
    "backend-customer-support-service|uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload|8002|http://localhost:8002/docs"
    
    "frontend-admin|npm run dev|3000|http://localhost:3000"
    "frontend-client|npm run dev|3001|http://localhost:3001"
)

# The array itself defines the startup sequence
STARTUP_ORDER=("${SERVICE_NAMES[@]}")

# Color Codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
echo_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
echo_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------

get_service_index() {
    local name=$1
    for i in "${!SERVICE_NAMES[@]}"; do
        if [[ "${SERVICE_NAMES[$i]}" == "$name" ]]; then
            echo "$i"
            return 0
        fi
    done
    return 1
}

check_health() {
    local service_name=$1
    local url=$2
    local timeout=120 # Max 120 seconds wait per service
    
    echo -n "Waiting for $service_name to become healthy "
    
    for ((i=1; i<=timeout; i++)); do
        # For Spring Boot, we check if the response contains "UP"
        # For Python/Frontend, just getting a HTTP 200/302 is enough
        if [[ "$url" == *"/actuator/health"* ]]; then
            status=$(curl -s "$url" | grep -o '"status":"UP"')
            if [ ! -z "$status" ]; then
                echo -e "\n${GREEN}✔ $service_name is UP!${NC}"
                return 0
            fi
        else
            http_code=$(curl -s -o /dev/null -w "%{http_code}" "$url")
            if [ "$http_code" == "200" ] || [ "$http_code" == "302" ]; then
                echo -e "\n${GREEN}✔ $service_name is UP!${NC}"
                return 0
            fi
        fi
        
        echo -n "."
        sleep 2
    done
    
    echo -e "\n${RED}✖ Timeout waiting for $service_name at $url${NC}"
    return 1
}

# ---------------------------------------------------------
# Core Actions
# ---------------------------------------------------------

get_pid_by_port() {
    local port=$1
    lsof -ti tcp:$port -s tcp:LISTEN | head -n 1
}

start_service() {
    local name=$1
    local idx=$(get_service_index "$name")
    
    if [ -z "$idx" ]; then
        echo_error "Unknown service: $name"
        return 1
    fi
    
    IFS='|' read -r dir cmd port url <<< "${SERVICE_CONFIGS[$idx]}"
    
    # Check if already running
    local existing_pid=$(get_pid_by_port $port)
    if [ ! -z "$existing_pid" ]; then
        echo_warn "$name is already running on port $port (PID: $existing_pid). Skipping."
        return 0
    fi
    
    echo_info "Starting $name on port $port..."
    
    # Open in new terminal window via AppleScript
    osascript -e "tell application \"Terminal\" to do script \"cd '$(pwd)/$dir' && $cmd\"" > /dev/null
    
    # Wait for healthcheck
    check_health "$name" "$url"
    local result=$?
    
    if [ $result -ne 0 ]; then
        echo_warn "Service $name may not have started properly. Proceeding anyway, but downstream services might fail."
    fi
}

stop_service() {
    local name=$1
    local idx=$(get_service_index "$name")
    
    if [ -z "$idx" ]; then
        echo_error "Unknown service: $name"
        return 1
    fi
    
    IFS='|' read -r dir cmd port url <<< "${SERVICE_CONFIGS[$idx]}"
    
    local pid=$(get_pid_by_port $port)
    if [ ! -z "$pid" ]; then
        echo_info "Stopping $name (PID: $pid)..."
        kill -15 $pid 2>/dev/null || true
        sleep 2
        local remaining_pid=$(get_pid_by_port $port)
        if [ ! -z "$remaining_pid" ]; then
            kill -9 $remaining_pid 2>/dev/null || true
        fi
        echo_info "$name stopped."
    else
        echo_warn "$name does not seem to be running on port $port."
    fi
}

restart_service() {
    local name=$1
    stop_service "$name"
    sleep 2
    start_service "$name"
}

# ---------------------------------------------------------
# CLI Processing
# ---------------------------------------------------------

show_help() {
    echo "Usage: ./manager.sh [command] [service]"
    echo ""
    echo "Commands:"
    echo "  start all          - Starts all services sequentially with health checks"
    echo "  start [service]    - Starts a specific service"
    echo "  stop all           - Stops all services"
    echo "  stop [service]     - Stops a specific service"
    echo "  restart [service]  - Restarts a specific service"
    echo "  status             - Shows what is currently running"
    echo ""
    echo "Available Services:"
    for service in "${STARTUP_ORDER[@]}"; do
        echo "  - $service"
    done
}

status_all() {
    echo "=============================="
    echo "Service Status Overview"
    echo "=============================="
    for i in "${!SERVICE_NAMES[@]}"; do
        name="${SERVICE_NAMES[$i]}"
        IFS='|' read -r dir cmd port url <<< "${SERVICE_CONFIGS[$i]}"
        pid=$(get_pid_by_port $port)
        if [ ! -z "$pid" ]; then
            printf "%-20s : \033[0;32mRUNNING\033[0m (Port %s, PID %s)\n" "$name" "$port" "$pid"
        else
            printf "%-20s : \033[0;31mSTOPPED\033[0m\n" "$name"
        fi
    done
}

# Main routing
action=$1
target=$2

case "$action" in
    start)
        if [ "$target" == "all" ]; then
            echo_info "Starting ALL services sequentially..."
            for service in "${STARTUP_ORDER[@]}"; do
                start_service "$service"
            done
        elif [ ! -z "$target" ]; then
            start_service "$target"
        else
            show_help
        fi
        ;;
    stop)
        if [ "$target" == "all" ]; then
            echo_info "Stopping ALL services..."
            # Stop in reverse order
            for (( idx=${#STARTUP_ORDER[@]}-1 ; idx>=0 ; idx-- )) ; do
                stop_service "${STARTUP_ORDER[idx]}"
            done
        elif [ ! -z "$target" ]; then
            stop_service "$target"
        else
            show_help
        fi
        ;;
    restart)
        if [ ! -z "$target" ] && [ "$target" != "all" ]; then
            restart_service "$target"
        else
            echo_error "Please specify a specific service to restart (restart all is not supported)."
        fi
        ;;
    status)
        status_all
        ;;
    *)
        show_help
        ;;
esac
