#!/bin/bash

# Wait for Redis to start
echo "Waiting for Redis to start..."
sleep 5

# Check if data is already loaded
LOADED=$(redis-cli FT.INFO cities_index 2>/dev/null | grep "num_docs" | awk '{print $2}')

if [ "$LOADED" == "" ] || [ "$LOADED" == "0" ]; then
    echo "Loading cities data into Redis..."
    
    # Create the search index
    redis-cli FT.CREATE cities_index ON JSON PREFIX 1 city: SCHEMA \
        $.geonameid AS geonameid NUMERIC SORTABLE \
        $.name AS name TEXT SORTABLE \
        $.asciiname AS asciiname TEXT SORTABLE \
        $.country_code AS country_code TAG SORTABLE \
        $.admin1_code AS admin1_code TAG \
        $.admin2_code AS admin2_code TAG \
        $.population AS population NUMERIC SORTABLE \
        $.latitude AS latitude NUMERIC SORTABLE \
        $.longitude AS longitude NUMERIC SORTABLE \
        $.feature_class AS feature_class TAG \
        $.feature_code AS feature_code TAG \
        $.timezone AS timezone TAG \
        $.elevation AS elevation NUMERIC
    
    # Load the RESP data
    echo "Loading RESP data..."
    cat /data/cities_data.resp | redis-cli --pipe
    
    echo "Data loading complete!"
    redis-cli FT.INFO cities_index
else
    echo "Data already loaded. Records: $LOADED"
fi