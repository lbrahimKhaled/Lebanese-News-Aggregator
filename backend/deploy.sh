#!/bin/bash

# Exit on error
set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting deployment process...${NC}"

# Function to build and copy wheel files
build_and_copy() {
    local package_dir=$1
    local package_name=$2
    
    echo -e "${BLUE}Building $package_name...${NC}"
    cd "$package_dir"
    poetry build
    cd - > /dev/null
    
    echo -e "${BLUE}Copying latest wheel file to vendor directory...${NC}"
    # Find the latest wheel file and copy it to vendor directory
    latest_wheel=$(ls -t "$package_dir/dist/$package_name"*.whl | head -n1)
    if [ -n "$latest_wheel" ]; then
        cp -f "$latest_wheel" "function-app/vendor/"
        echo -e "${GREEN}Copied $(basename "$latest_wheel")${NC}"
    else
        echo -e "${RED}No wheel file found for $package_name${NC}"
        exit 1
    fi
}

# Build and copy each package
build_and_copy "lna-db" "lna_db"
build_and_copy "lna-aggregators" "lna_aggregators"
build_and_copy "lna-crawlers" "lna_crawlers"

# Install packages in function-app
echo -e "${BLUE}Installing packages in function-app...${NC}"
cd function-app
pip install --upgrade --force-reinstall --no-deps ./vendor/*

echo -e "${GREEN}Deployment completed successfully!${NC}" 