# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a comprehensive search engine benchmark comparing Redis 8.2 (RediSearch + RedisJSON) against OpenSearch 2.11 using real-world geographic data. The project loads 32,325+ city records from the GeoNames cities15000 dataset and provides detailed performance analysis including single-query latency and concurrent load testing.

## Common Commands

### Environment Setup
```bash
# Start both search engines
docker-compose up -d

# Check service health
docker-compose ps

# Install Python dependencies
pip install -r requirements.txt
```

### Data Loading
```bash
# Load cities data into Redis (creates cities_index)
python load_cities_data.py

# Load cities data into OpenSearch (creates cities index with geo-point mapping)
python load_opensearch_data.py

# Alternative: Generate Redis RESP protocol file for bulk loading
python csv_to_redis.py
```

### Testing and Benchmarking
```bash
# Test Redis search interactively
python search_demo.py --interactive

# Test OpenSearch search interactively
python opensearch_demo.py --interactive

# Run comprehensive benchmark comparison
python benchmark_comparison.py

# Extended benchmark with custom parameters
python benchmark_comparison.py --iterations 50 --concurrent-users 20 --save results.json
```

## Architecture

### Data Flow
1. **Source Data**: `cities15000.txt` - Tab-delimited GeoNames dataset with 19 fields per city
2. **Data Loaders**: Transform and bulk-load data into both search engines with optimized mappings
3. **Search Interfaces**: Unified query interfaces for both engines supporting text search, filters, ranges, and geographic queries
4. **Benchmark Framework**: Statistical analysis framework measuring latency, throughput, and concurrent performance

### Core Components

**Search Engine Abstractions**:
- `CitiesSearchDemo` (Redis): Uses RediSearch FT.SEARCH commands with JSON document storage
- `OpenSearchCitiesDemo` (OpenSearch): Uses Elasticsearch DSL with Lucene-based indexing

**Data Processing Pipeline**:
- Both loaders handle the same 19-field city records but create engine-specific optimized schemas
- Redis: Creates TEXT, NUMERIC, and TAG fields with custom key prefixes (`city:{geonameid}`)
- OpenSearch: Creates geo_point mappings, custom analyzers, and completion suggesters

**Benchmark Infrastructure**:
- Single-query performance: Measures mean, median, P95, P99 latencies across predefined query patterns
- Concurrent testing: ThreadPoolExecutor-based load generation with configurable user counts
- Statistical analysis: Success rates, standard deviation, requests-per-second calculations

### Query Pattern Support
Both engines support equivalent query patterns but with different syntaxes:
- Text search: City names with fuzzy matching
- Structured filters: Country codes, population ranges, geographic bounding boxes
- Complex queries: Multi-field combinations (e.g., `@country_code:US @population:[500000 +inf]`)

### Data Schema
City records contain geographic, administrative, and demographic fields:
- **Identifiers**: geonameid, name, asciiname
- **Geographic**: latitude, longitude (geo_point in OpenSearch), timezone
- **Administrative**: country_code, admin1-4 codes, feature codes
- **Demographic**: population, elevation
- **Metadata**: alternatenames, modification_date

## Service Configuration

### Redis (Port 6379)
- Uses redis/redis-stack:latest with RedisJSON and RediSearch modules
- Index name: `cities_index`
- Document prefix: `city:{geonameid}`
- Memory-based storage with JSON document structure

### OpenSearch (Port 9200)
- Uses opensearchproject/opensearch:2.11.1 with security disabled
- Index name: `cities`
- Custom analyzers: city_analyzer with asciifolding
- Disk-based storage with 1GB heap allocation

### OpenSearch Dashboards (Port 5601)
- Optional visualization interface
- Connects to OpenSearch for query exploration and monitoring

## Performance Characteristics

### Expected Results
- **Redis**: Sub-millisecond latencies (0.3-0.7ms), 2,000-10,000 RPS concurrent
- **OpenSearch**: 45-60ms latencies, 200-300 RPS concurrent
- **Use Cases**: Redis for real-time exact matches; OpenSearch for full-text search and analytics

### Benchmark Queries
The benchmark suite tests 10 representative query patterns covering text search, filters, ranges, and geographic queries to provide comprehensive performance comparison across different search scenarios.