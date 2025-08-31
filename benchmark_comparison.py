#!/usr/bin/env python3
import time
import statistics
import json
import sys
import argparse
from typing import List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Import our demo classes
try:
    from search_demo import CitiesSearchDemo
    from opensearch_demo import OpenSearchCitiesDemo
except ImportError as e:
    print(f"Error importing demo classes: {e}")
    sys.exit(1)

class SearchBenchmark:
    def __init__(self, redis_host='localhost', redis_port=6379, 
                 opensearch_host='localhost', opensearch_port=9200):
        self.redis_demo = CitiesSearchDemo(redis_host, redis_port)
        self.opensearch_demo = OpenSearchCitiesDemo(opensearch_host, opensearch_port)
        
        # Benchmark queries with expected result patterns
        self.benchmark_queries = [
            ("London", "City name search"),
            ("Mumbai", "Major city search"),
            ("@country_code:US", "Country filter"),
            ("@country_code:IN", "Country filter (India)"),
            ("@population:[1000000 +inf]", "Population range (1M+)"),
            ("@population:[500000 +inf]", "Population range (500K+)"),
            ("New York", "Multi-word city search"),
            ("Tokyo", "Single word city search"),
            ("@country_code:GB", "Country filter (UK)"),
            ("@latitude:[40.0 41.0] @longitude:[-74.0 -73.0]", "Geographic bounding box")
        ]
    
    def test_connections(self) -> Tuple[bool, bool]:
        """Test connections to both systems"""
        print("Testing connections...")
        redis_ok = self.redis_demo.test_connection()
        opensearch_ok = self.opensearch_demo.test_connection()
        
        print(f"Redis connection: {'✅' if redis_ok else '❌'}")
        print(f"OpenSearch connection: {'✅' if opensearch_ok else '❌'}")
        
        return redis_ok, opensearch_ok
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get information about both systems"""
        redis_info = self.redis_demo.get_index_info()
        opensearch_info = self.opensearch_demo.get_index_info()
        
        return {
            'redis': {
                'documents': redis_info.get('num_docs', 'unknown'),
                'status': 'ok' if 'error' not in redis_info else 'error'
            },
            'opensearch': {
                'documents': opensearch_info.get('doc_count', 'unknown'),
                'index_size_mb': opensearch_info.get('index_size_mb', 'unknown'),
                'status': 'ok' if opensearch_info.get('exists', False) else 'error'
            }
        }
    
    def run_single_query_benchmark(self, query: str, iterations: int = 10) -> Dict[str, Any]:
        """Benchmark a single query against both systems"""
        redis_times = []
        opensearch_times = []
        redis_results = None
        opensearch_results = None
        
        # Warmup runs
        for _ in range(2):
            self.redis_demo.search_cities(query, limit=10)
            self.opensearch_demo.search_cities(query, limit=10)
        
        # Redis benchmark
        for i in range(iterations):
            result = self.redis_demo.search_cities(query, limit=10)
            if 'error' not in result:
                redis_times.append(result['latency_ms'])
                if redis_results is None:
                    redis_results = {
                        'total_results': result['total_results'],
                        'returned_results': result['returned_results']
                    }
        
        # OpenSearch benchmark
        for i in range(iterations):
            result = self.opensearch_demo.search_cities(query, limit=10)
            if 'error' not in result:
                opensearch_times.append(result['latency_ms'])
                if opensearch_results is None:
                    opensearch_results = {
                        'total_results': result['total_results'],
                        'returned_results': result['returned_results'],
                        'max_score': result.get('max_score', 0)
                    }
        
        # Calculate statistics
        redis_stats = self._calculate_stats(redis_times) if redis_times else None
        opensearch_stats = self._calculate_stats(opensearch_times) if opensearch_times else None
        
        return {
            'query': query,
            'redis': {
                'stats': redis_stats,
                'results': redis_results,
                'success_rate': len(redis_times) / iterations
            },
            'opensearch': {
                'stats': opensearch_stats,
                'results': opensearch_results,
                'success_rate': len(opensearch_times) / iterations
            }
        }
    
    def run_concurrent_benchmark(self, query: str, concurrent_users: int = 10, 
                                requests_per_user: int = 10) -> Dict[str, Any]:
        """Benchmark concurrent requests"""
        
        def redis_worker():
            times = []
            for _ in range(requests_per_user):
                result = self.redis_demo.search_cities(query, limit=10)
                if 'error' not in result:
                    times.append(result['latency_ms'])
            return times
        
        def opensearch_worker():
            times = []
            for _ in range(requests_per_user):
                result = self.opensearch_demo.search_cities(query, limit=10)
                if 'error' not in result:
                    times.append(result['latency_ms'])
            return times
        
        # Run Redis concurrent test
        redis_start = time.time()
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            redis_futures = [executor.submit(redis_worker) for _ in range(concurrent_users)]
            redis_all_times = []
            for future in as_completed(redis_futures):
                redis_all_times.extend(future.result())
        redis_duration = time.time() - redis_start
        
        # Run OpenSearch concurrent test
        opensearch_start = time.time()
        with ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            opensearch_futures = [executor.submit(opensearch_worker) for _ in range(concurrent_users)]
            opensearch_all_times = []
            for future in as_completed(opensearch_futures):
                opensearch_all_times.extend(future.result())
        opensearch_duration = time.time() - opensearch_start
        
        total_requests = concurrent_users * requests_per_user
        
        return {
            'query': query,
            'concurrent_users': concurrent_users,
            'requests_per_user': requests_per_user,
            'total_requests': total_requests,
            'redis': {
                'stats': self._calculate_stats(redis_all_times),
                'duration': redis_duration,
                'requests_per_second': len(redis_all_times) / redis_duration if redis_duration > 0 else 0,
                'success_rate': len(redis_all_times) / total_requests
            },
            'opensearch': {
                'stats': self._calculate_stats(opensearch_all_times),
                'duration': opensearch_duration,
                'requests_per_second': len(opensearch_all_times) / opensearch_duration if opensearch_duration > 0 else 0,
                'success_rate': len(opensearch_all_times) / total_requests
            }
        }
    
    def _calculate_stats(self, times: List[float]) -> Dict[str, float]:
        """Calculate statistics for response times"""
        if not times:
            return {}
        
        sorted_times = sorted(times)
        return {
            'count': len(times),
            'min': min(times),
            'max': max(times),
            'mean': statistics.mean(times),
            'median': statistics.median(times),
            'p95': sorted_times[int(0.95 * len(sorted_times))],
            'p99': sorted_times[int(0.99 * len(sorted_times))],
            'std_dev': statistics.stdev(times) if len(times) > 1 else 0
        }
    
    def run_full_benchmark(self, iterations: int = 10, concurrent_users: int = 10) -> Dict[str, Any]:
        """Run comprehensive benchmark"""
        print("🚀 Starting comprehensive benchmark...")
        
        # Test connections
        redis_ok, opensearch_ok = self.test_connections()
        if not (redis_ok and opensearch_ok):
            return {'error': 'Connection test failed'}
        
        # Get system info
        system_info = self.get_system_info()
        print(f"Redis: {system_info['redis']['documents']} documents")
        print(f"OpenSearch: {system_info['opensearch']['documents']} documents, {system_info['opensearch']['index_size_mb']:.2f} MB")
        print()
        
        results = {
            'system_info': system_info,
            'benchmark_config': {
                'iterations': iterations,
                'concurrent_users': concurrent_users,
                'timestamp': time.time()
            },
            'single_query_results': [],
            'concurrent_results': []
        }
        
        # Single query benchmarks
        print("📊 Running single query benchmarks...")
        for i, (query, description) in enumerate(self.benchmark_queries, 1):
            print(f"  [{i}/{len(self.benchmark_queries)}] {description}: {query}")
            result = self.run_single_query_benchmark(query, iterations)
            results['single_query_results'].append(result)
        
        # Concurrent benchmarks (subset of queries)
        print("\n🔥 Running concurrent benchmarks...")
        concurrent_queries = [
            ("London", "City name search"),
            ("@country_code:US", "Country filter"),
            ("@population:[1000000 +inf]", "Population range")
        ]
        
        for i, (query, description) in enumerate(concurrent_queries, 1):
            print(f"  [{i}/{len(concurrent_queries)}] {description}: {query}")
            result = self.run_concurrent_benchmark(query, concurrent_users, 10)
            results['concurrent_results'].append(result)
        
        return results
    
    def print_results(self, results: Dict[str, Any]):
        """Print benchmark results in a readable format"""
        if 'error' in results:
            print(f"❌ Benchmark failed: {results['error']}")
            return
        
        print("\n" + "="*80)
        print("📈 BENCHMARK RESULTS")
        print("="*80)
        
        # System info
        system_info = results['system_info']
        print(f"\n🏗️  System Information:")
        print(f"   Redis: {system_info['redis']['documents']} documents")
        print(f"   OpenSearch: {system_info['opensearch']['documents']} documents, {system_info['opensearch'].get('index_size_mb', 0):.2f} MB")
        
        # Single query results
        print(f"\n📊 Single Query Performance (avg of {results['benchmark_config']['iterations']} runs):")
        print("-" * 120)
        print(f"{'Query':<40} {'Redis (ms)':<15} {'OpenSearch (ms)':<18} {'Winner':<10} {'Results':<15}")
        print("-" * 120)
        
        redis_wins = 0
        opensearch_wins = 0
        
        for result in results['single_query_results']:
            query = result['query'][:38] + ".." if len(result['query']) > 40 else result['query']
            
            redis_mean = result['redis']['stats']['mean'] if result['redis']['stats'] else float('inf')
            opensearch_mean = result['opensearch']['stats']['mean'] if result['opensearch']['stats'] else float('inf')
            
            if redis_mean < opensearch_mean:
                winner = "Redis"
                redis_wins += 1
            elif opensearch_mean < redis_mean:
                winner = "OpenSearch"
                opensearch_wins += 1
            else:
                winner = "Tie"
            
            redis_results = result['redis']['results']['total_results'] if result['redis']['results'] else 0
            opensearch_results = result['opensearch']['results']['total_results'] if result['opensearch']['results'] else 0
            
            print(f"{query:<40} {redis_mean:<15.3f} {opensearch_mean:<18.3f} {winner:<10} R:{redis_results} OS:{opensearch_results}")
        
        print("-" * 120)
        print(f"Single Query Winners: Redis: {redis_wins}, OpenSearch: {opensearch_wins}")
        
        # Concurrent results
        if results['concurrent_results']:
            print(f"\n🔥 Concurrent Performance ({results['benchmark_config']['concurrent_users']} users, 10 req/user):")
            print("-" * 100)
            print(f"{'Query':<30} {'System':<12} {'RPS':<8} {'Mean (ms)':<12} {'P95 (ms)':<10} {'Success %':<10}")
            print("-" * 100)
            
            for result in results['concurrent_results']:
                query = result['query'][:28] + ".." if len(result['query']) > 30 else result['query']
                
                redis_stats = result['redis']['stats']
                opensearch_stats = result['opensearch']['stats']
                
                print(f"{query:<30} {'Redis':<12} {result['redis']['requests_per_second']:<8.0f} {redis_stats['mean']:<12.3f} {redis_stats['p95']:<10.3f} {result['redis']['success_rate']*100:<10.1f}")
                print(f"{'':<30} {'OpenSearch':<12} {result['opensearch']['requests_per_second']:<8.0f} {opensearch_stats['mean']:<12.3f} {opensearch_stats['p95']:<10.3f} {result['opensearch']['success_rate']*100:<10.1f}")
                print()
        
        print("="*80)
    
    def save_results(self, results: Dict[str, Any], filename: str = None):
        """Save results to JSON file"""
        if not filename:
            timestamp = int(time.time())
            filename = f"benchmark_results_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Results saved to: {filename}")

def main():
    parser = argparse.ArgumentParser(description='Redis vs OpenSearch Benchmark')
    parser.add_argument('--redis-host', default='localhost', help='Redis host')
    parser.add_argument('--redis-port', type=int, default=6379, help='Redis port')
    parser.add_argument('--opensearch-host', default='localhost', help='OpenSearch host')
    parser.add_argument('--opensearch-port', type=int, default=9200, help='OpenSearch port')
    parser.add_argument('--iterations', type=int, default=10, help='Iterations per query')
    parser.add_argument('--concurrent-users', type=int, default=10, help='Concurrent users for load test')
    parser.add_argument('--save', help='Save results to JSON file')
    
    args = parser.parse_args()
    
    benchmark = SearchBenchmark(
        args.redis_host, args.redis_port,
        args.opensearch_host, args.opensearch_port
    )
    
    results = benchmark.run_full_benchmark(args.iterations, args.concurrent_users)
    benchmark.print_results(results)
    
    if args.save:
        benchmark.save_results(results, args.save)

if __name__ == "__main__":
    main()