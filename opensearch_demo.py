#!/usr/bin/env python3
import time
import json
import argparse
import sys
from typing import List, Dict, Any
from opensearchpy import OpenSearch

# Fix console encoding issues on Windows
if sys.platform == "win32":
    import os
    os.system("chcp 65001 >nul")
    sys.stdout.reconfigure(encoding='utf-8')

class OpenSearchCitiesDemo:
    def __init__(self, host='localhost', port=9200):
        self.client = OpenSearch(
            hosts=[{'host': host, 'port': port}],
            http_compress=True,
            use_ssl=False,
            verify_certs=False,
            ssl_assert_hostname=False,
            ssl_show_warn=False,
        )
        self.index_name = 'cities'
    
    def test_connection(self) -> bool:
        """Test OpenSearch connection"""
        try:
            info = self.client.info()
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def get_index_info(self) -> Dict[str, Any]:
        """Get search index information"""
        try:
            stats = self.client.indices.stats(index=self.index_name)
            return {
                'doc_count': stats['_all']['primaries']['docs']['count'],
                'index_size_mb': stats['_all']['primaries']['store']['size_in_bytes'] / (1024*1024),
                'exists': True
            }
        except Exception as e:
            return {'error': str(e), 'exists': False}
    
    def search_cities(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Search cities data with latency measurement"""
        start_time = time.perf_counter()
        
        try:
            # Parse different query types
            search_body = self._build_search_query(query, limit)
            
            # Execute search
            result = self.client.search(
                index=self.index_name,
                body=search_body
            )
            
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            
            # Parse results
            hits = result['hits']
            total_results = hits['total']['value'] if isinstance(hits['total'], dict) else hits['total']
            
            documents = []
            for hit in hits['hits']:
                documents.append({
                    'id': hit['_id'],
                    'score': hit['_score'],
                    'data': hit['_source']
                })
            
            return {
                'total_results': total_results,
                'returned_results': len(documents),
                'latency_ms': round(latency_ms, 3),
                'documents': documents,
                'max_score': hits.get('max_score', 0)
            }
            
        except Exception as e:
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            return {
                'error': str(e),
                'latency_ms': round(latency_ms, 3)
            }
    
    def _build_search_query(self, query: str, limit: int) -> Dict[str, Any]:
        """Build OpenSearch query based on input"""
        
        # Handle different query patterns
        if query.startswith('@country_code:'):
            # Country code filter
            country = query.split(':', 1)[1]
            return {
                "query": {
                    "term": {"country_code": country}
                },
                "size": limit,
                "sort": [{"population": {"order": "desc"}}]
            }
        
        elif query.startswith('@population:'):
            # Population range query
            range_part = query.split(':', 1)[1].strip('[]')
            if ' +inf' in range_part:
                min_pop = int(range_part.replace(' +inf', ''))
                return {
                    "query": {
                        "range": {"population": {"gte": min_pop}}
                    },
                    "size": limit,
                    "sort": [{"population": {"order": "desc"}}]
                }
        
        elif '@country_code:' in query and '@population:' in query:
            # Complex query with country and population
            parts = query.split()
            country = None
            min_pop = None
            
            for part in parts:
                if part.startswith('@country_code:'):
                    country = part.split(':', 1)[1]
                elif part.startswith('@population:'):
                    range_part = part.split(':', 1)[1].strip('[]')
                    if ' +inf' in range_part:
                        min_pop = int(range_part.replace(' +inf', ''))
            
            must_clauses = []
            if country:
                must_clauses.append({"term": {"country_code": country}})
            if min_pop:
                must_clauses.append({"range": {"population": {"gte": min_pop}}})
            
            return {
                "query": {
                    "bool": {"must": must_clauses}
                },
                "size": limit,
                "sort": [{"population": {"order": "desc"}}]
            }
        
        elif '@latitude:' in query and '@longitude:' in query:
            # Geographic bounding box search
            import re
            lat_match = re.search(r'@latitude:\[([0-9.-]+) ([0-9.-]+)\]', query)
            lng_match = re.search(r'@longitude:\[([0-9.-]+) ([0-9.-]+)\]', query)
            
            if lat_match and lng_match:
                lat_min, lat_max = float(lat_match.group(1)), float(lat_match.group(2))
                lng_min, lng_max = float(lng_match.group(1)), float(lng_match.group(2))
                
                return {
                    "query": {
                        "geo_bounding_box": {
                            "location": {
                                "top_left": {"lat": lat_max, "lon": lng_min},
                                "bottom_right": {"lat": lat_min, "lon": lng_max}
                            }
                        }
                    },
                    "size": limit,
                    "sort": [{"population": {"order": "desc"}}]
                }
        
        # Default: multi-match text search
        return {
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["name^2", "asciiname^1.5", "alternatenames"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            },
            "size": limit,
            "sort": [
                {"_score": {"order": "desc"}},
                {"population": {"order": "desc"}}
            ]
        }
    
    def run_demo_searches(self):
        """Run demonstration searches"""
        print("=== OpenSearch Cities Search Demo ===\n")
        
        # Check connection
        if not self.test_connection():
            print("❌ Failed to connect to OpenSearch")
            return
        print("✅ Connected to OpenSearch")
        
        # Check index
        index_info = self.get_index_info()
        if not index_info.get('exists', False):
            print(f"❌ Index error: {index_info.get('error', 'Index not found')}")
            return
        
        print(f"📊 Index: {index_info.get('doc_count', 'unknown')} documents indexed")
        print(f"💾 Index size: {index_info.get('index_size_mb', 0):.2f} MB\n")
        
        # Demo searches - same as Redis for comparison
        demo_queries = [
            ("London", "Search for city name"),
            ("@country_code:US", "Search for US cities"),
            ("@country_code:IN", "Search for Indian cities"),
            ("Mumbai", "Search for Mumbai"),
            ("@population:[1000000 +inf]", "Cities with population > 1M"),
            ("@country_code:FR @population:[100000 +inf]", "Large French cities"),
            ("New York", "Search for New York"),
            ("Tokyo", "Search for Tokyo"),
            ("@latitude:[40.0 41.0] @longitude:[-74.0 -73.0]", "Cities in NYC area by coordinates")
        ]
        
        for query, description in demo_queries:
            print(f"🔍 {description}")
            print(f"Query: {query}")
            
            result = self.search_cities(query, limit=5)
            
            if 'error' in result:
                print(f"❌ Error: {result['error']} (Latency: {result['latency_ms']}ms)\n")
                continue
            
            print(f"📈 Results: {result['total_results']} total, showing {result['returned_results']}")
            print(f"⚡ Latency: {result['latency_ms']}ms")
            if result.get('max_score'):
                print(f"🎯 Max Score: {result['max_score']:.3f}")
            
            for i, doc in enumerate(result['documents'][:3], 1):
                data = doc['data']
                score = f" (score: {doc['score']:.3f})" if doc['score'] else ""
                print(f"  {i}. {data['name']} ({data['asciiname']}) - {data['country_code']}, Pop: {data['population']:,}{score}")
            
            print()
    
    def interactive_search(self):
        """Interactive search mode"""
        print("=== Interactive OpenSearch Cities Search ===")
        print("Enter search queries (type 'quit' to exit):")
        print("Examples:")
        print("  - London (city name)")
        print("  - @country_code:US (country search)")
        print("  - @population:[1000000 +inf] (population range)")
        print("  - @country_code:IN Mumbai (complex search)")
        print()
        
        while True:
            try:
                query = input("Search> ").strip()
                if query.lower() in ['quit', 'exit', 'q']:
                    break
                
                if not query:
                    continue
                
                result = self.search_cities(query, limit=10)
                
                if 'error' in result:
                    print(f"❌ Error: {result['error']} (Latency: {result['latency_ms']}ms)")
                    continue
                
                print(f"📈 Found {result['total_results']} results in {result['latency_ms']}ms")
                if result.get('max_score'):
                    print(f"🎯 Max Score: {result['max_score']:.3f}")
                
                for i, doc in enumerate(result['documents'], 1):
                    data = doc['data']
                    score = f" (score: {doc['score']:.3f})" if doc['score'] else ""
                    print(f"  {i}. {data['name']} ({data['asciiname']}){score}")
                    print(f"      {data['country_code']}, Pop: {data['population']:,}, Coords: ({data['latitude']:.4f}, {data['longitude']:.4f})")
                
                print()
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(description='OpenSearch Cities Search Demo')
    parser.add_argument('--host', default='localhost', help='OpenSearch host')
    parser.add_argument('--port', type=int, default=9200, help='OpenSearch port')
    parser.add_argument('--interactive', '-i', action='store_true', help='Interactive mode')
    
    args = parser.parse_args()
    
    demo = OpenSearchCitiesDemo(host=args.host, port=args.port)
    
    if args.interactive:
        demo.interactive_search()
    else:
        demo.run_demo_searches()

if __name__ == "__main__":
    main()