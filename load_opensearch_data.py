#!/usr/bin/env python3
import json
import sys
import time
from opensearchpy import OpenSearch, helpers
from typing import Iterator, Dict, Any

def load_cities_to_opensearch():
    """Load GeoNames cities15000 data into OpenSearch with proper indexing"""
    
    # Connect to OpenSearch
    try:
        client = OpenSearch(
            hosts=[{'host': 'localhost', 'port': 9200}],
            http_compress=True,
            use_ssl=False,
            verify_certs=False,
            ssl_assert_hostname=False,
            ssl_show_warn=False,
        )
        
        # Test connection
        info = client.info()
        print(f"Connected to OpenSearch successfully! Version: {info['version']['number']}")
        
    except Exception as e:
        print(f"Failed to connect to OpenSearch: {e}")
        return False
    
    # Create index with mapping
    index_name = 'cities'
    
    # Delete index if it exists
    try:
        if client.indices.exists(index=index_name):
            client.indices.delete(index=index_name)
            print(f"Deleted existing index: {index_name}")
    except Exception as e:
        print(f"Note: Could not delete index: {e}")
    
    # Create index mapping optimized for city data
    mapping = {
        "settings": {
            "number_of_shards": 1,
            "number_of_replicas": 0,
            "analysis": {
                "analyzer": {
                    "city_analyzer": {
                        "type": "custom",
                        "tokenizer": "standard",
                        "filter": ["lowercase", "asciifolding"]
                    }
                }
            }
        },
        "mappings": {
            "properties": {
                "geonameid": {"type": "long"},
                "name": {
                    "type": "text",
                    "analyzer": "city_analyzer",
                    "fields": {
                        "keyword": {"type": "keyword"},
                        "suggest": {"type": "completion"}
                    }
                },
                "asciiname": {
                    "type": "text", 
                    "analyzer": "city_analyzer",
                    "fields": {"keyword": {"type": "keyword"}}
                },
                "alternatenames": {"type": "text", "analyzer": "city_analyzer"},
                "location": {"type": "geo_point"},
                "latitude": {"type": "float"},
                "longitude": {"type": "float"},
                "feature_class": {"type": "keyword"},
                "feature_code": {"type": "keyword"},
                "country_code": {"type": "keyword"},
                "cc2": {"type": "keyword"},
                "admin1_code": {"type": "keyword"},
                "admin2_code": {"type": "keyword"},
                "admin3_code": {"type": "keyword"},
                "admin4_code": {"type": "keyword"},
                "population": {"type": "long"},
                "elevation": {"type": "integer"},
                "dem": {"type": "integer"},
                "timezone": {"type": "keyword"},
                "modification_date": {"type": "date", "format": "yyyy-MM-dd"}
            }
        }
    }
    
    try:
        client.indices.create(index=index_name, body=mapping)
        print(f"Created index: {index_name}")
    except Exception as e:
        print(f"Failed to create index: {e}")
        return False
    
    def generate_docs() -> Iterator[Dict[str, Any]]:
        """Generator for city documents"""
        with open('cities15000.txt', 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                fields = line.strip().split('\t')
                
                if len(fields) >= 19:
                    try:
                        lat = float(fields[4]) if fields[4] else None
                        lng = float(fields[5]) if fields[5] else None
                        
                        doc = {
                            '_index': index_name,
                            '_id': fields[0],  # Use geonameid as document ID
                            '_source': {
                                'geonameid': int(fields[0]) if fields[0] else None,
                                'name': fields[1],
                                'asciiname': fields[2],
                                'alternatenames': fields[3],
                                'latitude': lat,
                                'longitude': lng,
                                'location': {"lat": lat, "lon": lng} if lat and lng else None,
                                'feature_class': fields[6],
                                'feature_code': fields[7],
                                'country_code': fields[8],
                                'cc2': fields[9],
                                'admin1_code': fields[10],
                                'admin2_code': fields[11],
                                'admin3_code': fields[12],
                                'admin4_code': fields[13],
                                'population': int(fields[14]) if fields[14] else 0,
                                'elevation': int(fields[15]) if fields[15] else None,
                                'dem': int(fields[16]) if fields[16] else None,
                                'timezone': fields[17],
                                'modification_date': fields[18]
                            }
                        }
                        
                        # Add name suggestion
                        if fields[1]:
                            doc['_source']['name_suggest'] = {
                                "input": [fields[1], fields[2]] if fields[2] != fields[1] else [fields[1]]
                            }
                        
                        yield doc
                        
                    except (ValueError, IndexError) as e:
                        print(f"Error processing line {line_num}: {e}")
                        continue
    
    # Bulk load documents
    print("Loading cities data...")
    start_time = time.time()
    
    try:
        # Use helpers.bulk for efficient loading
        success_count = 0
        error_count = 0
        
        for success, info in helpers.parallel_bulk(
            client,
            generate_docs(),
            index=index_name,
            chunk_size=1000,
            max_chunk_bytes=10 * 1024 * 1024,  # 10MB
            thread_count=4
        ):
            if success:
                success_count += 1
            else:
                error_count += 1
                print(f"Failed to index document: {info}")
            
            if (success_count + error_count) % 1000 == 0:
                print(f"Processed {success_count + error_count} records...")
        
        end_time = time.time()
        load_time = end_time - start_time
        
        # Refresh index to make documents searchable
        client.indices.refresh(index=index_name)
        
        # Get index stats
        stats = client.indices.stats(index=index_name)
        doc_count = stats['_all']['primaries']['docs']['count']
        index_size = stats['_all']['primaries']['store']['size_in_bytes']
        
        print(f"\nData loading complete!")
        print(f"Successfully indexed: {success_count} documents")
        print(f"Errors: {error_count}")
        print(f"Total documents in index: {doc_count}")
        print(f"Index size: {index_size / (1024*1024):.2f} MB")
        print(f"Load time: {load_time:.2f} seconds")
        print(f"Documents per second: {doc_count / load_time:.0f}")
        
        return True
        
    except Exception as e:
        print(f"Failed to load data: {e}")
        return False

if __name__ == "__main__":
    # Check if opensearchpy is installed
    try:
        import opensearchpy
        print(f"OpenSearch Python client version: {opensearchpy.__version__}")
    except ImportError:
        print("Error: opensearch-py not installed. Run: pip install opensearch-py")
        sys.exit(1)
    
    load_cities_to_opensearch()