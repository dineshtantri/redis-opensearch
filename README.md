# Redis vs OpenSearch Cities Search Benchmark

A comprehensive comparison between Redis 8.2 (with RedisJSON and RediSearch) and OpenSearch 2.11 using 25,000+ city records from GeoNames cities15000 dataset. Includes performance benchmarking, latency measurements, and concurrent load testing.

## Features

- **Dual search engines**: Redis 8.2 (RediSearch + RedisJSON) and OpenSearch 2.11
- **25,000+ city records** from GeoNames cities15000 dataset
- **Performance benchmarking** with comprehensive metrics
- **Concurrent load testing** with configurable users and requests
- **Latency measurement** and statistical analysis
- **Geographic search**: cities by name, country, population, coordinates
- **Interactive search modes** for both engines
- **Real geographic data** with population, coordinates, timezones

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Start both Redis and OpenSearch
docker-compose up -d

# Wait for services to be ready (check health)
docker-compose ps

# Install Python dependencies
pip install -r requirements.txt

# Load data into Redis
python load_cities_data.py

# Load data into OpenSearch
python load_opensearch_data.py

# Run benchmark comparison
python benchmark_comparison.py
```

### Individual Testing

```bash
# Test Redis search
python search_demo.py
python search_demo.py --interactive

# Test OpenSearch
python opensearch_demo.py
python opensearch_demo.py --interactive

# Access OpenSearch Dashboards (optional)
# http://localhost:5601
```

## Search Examples

The demo includes various search patterns:

### Basic Searches
- `London` - Search for city name
- `Mumbai` - Search for Mumbai
- `Tokyo` - Search for Tokyo

### Advanced Searches
- `@country_code:US` - Search for US cities
- `@country_code:IN` - Search for Indian cities
- `@population:[1000000 +inf]` - Cities with population > 1M
- `@country_code:FR @population:[100000 +inf]` - Large French cities
- `@latitude:[40.0 41.0] @longitude:[-74.0 -73.0]` - Cities in NYC area by coordinates

### Interactive Mode
```bash
python search_demo.py --interactive
```

## Data Structure

Each city record is stored as JSON with the following fields from GeoNames:
- `geonameid` - Unique GeoNames ID (indexed, sortable)
- `name` - City name in UTF-8 (indexed, sortable)
- `asciiname` - ASCII version of name (indexed, sortable)  
- `country_code` - ISO 2-letter country code (indexed, sortable)
- `admin1_code` - State/province code (indexed)
- `admin2_code` - County/region code (indexed)
- `population` - Population count (indexed, sortable)
- `latitude` - Decimal degrees (indexed, sortable)
- `longitude` - Decimal degrees (indexed, sortable)
- `feature_class` - Geographic feature class (indexed)
- `feature_code` - Geographic feature code (indexed)
- `timezone` - IANA timezone ID (indexed)
- `elevation` - Elevation in meters (indexed)
- `alternatenames` - Alternative names
- `modification_date` - Last update date

## Performance

- **25,000+ city records** from GeoNames cities15000
- **Sub-millisecond searches** for indexed fields
- **Full-text search** across city names
- **Geographic range queries** on coordinates and population
- **Memory-efficient** JSON storage

## Benchmarking

### Run Full Benchmark Suite
```bash
# Basic benchmark (10 iterations per query)
python benchmark_comparison.py

# Extended benchmark with more iterations and concurrent users
python benchmark_comparison.py --iterations 50 --concurrent-users 20

# Save results to file
python benchmark_comparison.py --save benchmark_results.json
```

### Benchmark Features
- **Single query performance**: Mean, median, P95, P99 latencies
- **Concurrent load testing**: Multiple users, requests per second
- **Statistical analysis**: Standard deviation, success rates
- **Query variety**: Text search, filters, ranges, geographic queries

### Expected Performance Characteristics
- **Redis**: Sub-millisecond responses, excellent for exact matches
- **OpenSearch**: Higher latency but better relevance scoring and full-text search
- **Concurrent**: Both scale well, Redis typically faster under load

## Data Loading

### Redis
```bash
python load_cities_data.py
```

### OpenSearch
```bash
python load_opensearch_data.py
```

### Alternative: RESP Protocol (Redis only)
```bash
python csv_to_redis.py
cat cities_data.resp | redis-cli --pipe
```

## Files

### Core
- `docker-compose.yml` - Complete deployment with Redis + OpenSearch
- `cities15000.txt` - GeoNames cities dataset (tab-delimited)
- `requirements.txt` - Python dependencies (redis, opensearch-py)

### Data Loading
- `load_cities_data.py` - Load data into Redis
- `load_opensearch_data.py` - Load data into OpenSearch with optimized mapping
- `csv_to_redis.py` - Convert data to Redis RESP protocol
- `load_data.sh` - Shell script for Redis data loading

### Search & Demo
- `search_demo.py` - Redis search demonstration
- `opensearch_demo.py` - OpenSearch search demonstration
- `benchmark_comparison.py` - Comprehensive benchmark suite

### Configuration
- `redis.conf` - Redis configuration with modules

## Requirements

- Docker and Docker Compose
- Python 3.7+ (for benchmarking scripts)
- Python packages: `pip install -r requirements.txt`
  - `redis==5.0.1`
  - `opensearch-py==2.4.2`

## Service Ports

- **Redis**: `localhost:6379`
- **OpenSearch**: `localhost:9200`
- **OpenSearch Dashboards**: `localhost:5601` (optional UI)

## Data Source

This demo uses the **GeoNames cities15000** dataset:
- Contains cities with population > 15,000 or capital cities
- Approximately 25,000 cities worldwide
- Licensed under Creative Commons Attribution 4.0
- Updated regularly by GeoNames.org
- Downloaded from: https://download.geonames.org/export/dump/

## Architecture Comparison

### Redis (RediSearch + RedisJSON)
- **Storage**: JSON documents with Redis-native indexing
- **Strengths**: Ultra-fast queries, sub-millisecond latencies, memory-efficient
- **Best for**: Exact matches, structured queries, real-time applications
- **Query Language**: RediSearch query syntax

### OpenSearch
- **Storage**: Lucene-based inverted indices with document storage
- **Strengths**: Relevance scoring, complex full-text search, analytics
- **Best for**: Text search, fuzzy matching, complex aggregations
- **Query Language**: Elasticsearch DSL

### When to Use Which
- **Redis**: Real-time apps, exact lookups, low-latency requirements
- **OpenSearch**: Content search, analytics, complex text queries

## Notes

- Both systems auto-create optimized indices for geographic data
- Health checks ensure reliable container startup
- Supports population-based filtering and coordinate ranges
- Real-world geographic data with accurate coordinates and population figures
- Benchmark results saved in JSON format for analysis