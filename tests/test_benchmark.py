"""Benchmark tests for spatial indexing performance."""

import pytest
import time
from td_engine.spatial import NaiveSpatialIndex
from td_engine.enemy import Enemy
from td_engine.core import Vec2
from td_engine.path import Path


def create_enemies(count: int, spread: float = 1000.0) -> list[Enemy]:
    """
    Create a list of test enemies spread across an area.
    
    Args:
        count: Number of enemies to create
        spread: Size of the area to spread enemies across
        
    Returns:
        List of Enemy instances
    """
    enemies = []
    for i in range(count):
        x = (i % 100) * (spread / 100)
        y = (i // 100) * (spread / 100)
        enemy = Enemy(
            pos=Vec2(x, y),
            hp=100,
            speed=5,
            path=Path([Vec2(x, y), Vec2(x + 10, y)])
        )
        enemies.append(enemy)
    return enemies


@pytest.mark.benchmark
def test_naive_index_10_enemies():
    """Benchmark NaiveSpatialIndex with 10 enemies."""
    enemies = create_enemies(10)
    index = NaiveSpatialIndex(enemies)
    
    start = time.perf_counter()
    for _ in range(1000):
        list(index.query_circle(Vec2(500, 500), 100))
    elapsed = time.perf_counter() - start
    
    print(f"\n10 enemies: {elapsed:.4f}s for 1000 queries ({elapsed/1000*1000:.2f}ms per query)")


@pytest.mark.benchmark
def test_naive_index_100_enemies():
    """Benchmark NaiveSpatialIndex with 100 enemies."""
    enemies = create_enemies(100)
    index = NaiveSpatialIndex(enemies)
    
    start = time.perf_counter()
    for _ in range(1000):
        list(index.query_circle(Vec2(500, 500), 100))
    elapsed = time.perf_counter() - start
    
    print(f"\n100 enemies: {elapsed:.4f}s for 1000 queries ({elapsed/1000*1000:.2f}ms per query)")


@pytest.mark.benchmark
def test_naive_index_500_enemies():
    """Benchmark NaiveSpatialIndex with 500 enemies."""
    enemies = create_enemies(500)
    index = NaiveSpatialIndex(enemies)
    
    start = time.perf_counter()
    for _ in range(1000):
        list(index.query_circle(Vec2(500, 500), 100))
    elapsed = time.perf_counter() - start
    
    print(f"\n500 enemies: {elapsed:.4f}s for 1000 queries ({elapsed/1000*1000:.2f}ms per query)")


@pytest.mark.benchmark
def test_naive_index_1000_enemies():
    """Benchmark NaiveSpatialIndex with 1000 enemies."""
    enemies = create_enemies(1000)
    index = NaiveSpatialIndex(enemies)
    
    start = time.perf_counter()
    for _ in range(1000):
        list(index.query_circle(Vec2(500, 500), 100))
    elapsed = time.perf_counter() - start
    
    print(f"\n1000 enemies: {elapsed:.4f}s for 1000 queries ({elapsed/1000*1000:.2f}ms per query)")
    
    # Performance assertion: should complete in reasonable time
    # On modern hardware, 1000 queries over 1000 enemies should be < 1 second
    assert elapsed < 1.0, f"Query too slow: {elapsed:.4f}s"


@pytest.mark.benchmark
def test_naive_index_rebuild_performance():
    """Benchmark rebuild performance."""
    enemies = create_enemies(1000)
    index = NaiveSpatialIndex(enemies)
    
    start = time.perf_counter()
    for _ in range(1000):
        index.rebuild(enemies)
    elapsed = time.perf_counter() - start
    
    print(f"\nRebuild 1000 times with 1000 enemies: {elapsed:.4f}s ({elapsed/1000*1000:.2f}ms per rebuild)")


def test_query_circle_correctness():
    """Verify that query_circle returns correct results."""
    enemies = [
        Enemy(pos=Vec2(0, 0), hp=100, speed=5, path=Path([Vec2(0, 0), Vec2(10, 0)])),
        Enemy(pos=Vec2(50, 0), hp=100, speed=5, path=Path([Vec2(50, 0), Vec2(60, 0)])),
        Enemy(pos=Vec2(0, 50), hp=100, speed=5, path=Path([Vec2(0, 50), Vec2(10, 50)])),
        Enemy(pos=Vec2(100, 100), hp=100, speed=5, path=Path([Vec2(100, 100), Vec2(110, 100)])),
    ]
    
    index = NaiveSpatialIndex(enemies)
    
    # Query at origin with radius 60 should find first 3 enemies
    results = list(index.query_circle(Vec2(0, 0), 60))
    assert len(results) == 3
    
    # Query at (100, 100) with small radius should find only last enemy
    results = list(index.query_circle(Vec2(100, 100), 10))
    assert len(results) == 1
    assert results[0].pos.x == 100
    
    # Query with very large radius should find all
    results = list(index.query_circle(Vec2(0, 0), 200))
    assert len(results) == 4


@pytest.mark.benchmark
def test_uniform_grid_1000_enemies():
    """Benchmark UniformGrid with 1000 enemies."""
    from td_engine.spatial import UniformGrid
    
    enemies = create_enemies(1000)
    index = UniformGrid(enemies, world_size=1000.0, cell_size=100.0)
    
    start = time.perf_counter()
    for _ in range(1000):
        list(index.query_circle(Vec2(500, 500), 100))
    elapsed = time.perf_counter() - start
    
    print(f"\nUniformGrid 1000 enemies: {elapsed:.4f}s for 1000 queries ({elapsed/1000*1000:.2f}ms per query)")
    
    # Should be faster than naive index
    assert elapsed < 0.5, f"Grid query too slow: {elapsed:.4f}s"


@pytest.mark.benchmark
def test_compare_naive_vs_grid():
    """Compare performance of NaiveSpatialIndex vs UniformGrid."""
    from td_engine.spatial import UniformGrid
    
    enemies = create_enemies(1000)
    
    # Benchmark naive index
    naive_index = NaiveSpatialIndex(enemies)
    start = time.perf_counter()
    for _ in range(100):
        list(naive_index.query_circle(Vec2(500, 500), 100))
    naive_time = time.perf_counter() - start
    
    # Benchmark grid index
    grid_index = UniformGrid(enemies, world_size=1000.0, cell_size=100.0)
    start = time.perf_counter()
    for _ in range(100):
        list(grid_index.query_circle(Vec2(500, 500), 100))
    grid_time = time.perf_counter() - start
    
    speedup = naive_time / grid_time if grid_time > 0 else 0
    print(f"\nNaive: {naive_time:.4f}s, Grid: {grid_time:.4f}s, Speedup: {speedup:.2f}x")
    
    # Grid should be faster
    assert grid_time < naive_time, "Grid index should be faster than naive"


def test_uniform_grid_correctness():
    """Verify UniformGrid returns same results as naive index."""
    from td_engine.spatial import UniformGrid
    
    enemies = create_enemies(100)
    
    naive_index = NaiveSpatialIndex(enemies)
    grid_index = UniformGrid(enemies, world_size=1000.0, cell_size=100.0)
    
    # Query at various positions
    test_positions = [
        (Vec2(0, 0), 50),
        (Vec2(500, 500), 100),
        (Vec2(900, 900), 150),
    ]
    
    for pos, radius in test_positions:
        naive_results = list(naive_index.query_circle(pos, radius))
        grid_results = list(grid_index.query_circle(pos, radius))
        
        # Compare by length and IDs (since Enemy can't be hashed)
        assert len(naive_results) == len(grid_results), f"Results differ at {pos} with radius {radius}"
        
        # Sort by position for consistent comparison
        naive_sorted = sorted(naive_results, key=lambda e: (e.pos.x, e.pos.y))
        grid_sorted = sorted(grid_results, key=lambda e: (e.pos.x, e.pos.y))
        
        for n, g in zip(naive_sorted, grid_sorted):
            assert n.pos.x == g.pos.x and n.pos.y == g.pos.y


# Note: To run only benchmark tests, use:
# pytest tests/test_benchmark.py -v -m benchmark -s
#
# Expected output will show timing for different enemy counts,
# helping identify at what point a grid-based index becomes necessary.
#
# Typical breakpoint: ~500-1000 enemies for real-time games (60fps = 16ms frame budget)
