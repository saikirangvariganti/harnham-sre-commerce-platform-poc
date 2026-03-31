// Bulkhead pattern implementation for commerce services.
// Isolates resource pools per downstream dependency to prevent
// a single slow service from exhausting all available connections.
package resilience

import (
	"context"
	"errors"
	"sync"
	"time"
)

// ErrBulkheadFull is returned when the bulkhead semaphore is exhausted.
var ErrBulkheadFull = errors.New("bulkhead: max concurrent requests reached")

// ErrBulkheadTimeout is returned when waiting for a bulkhead slot times out.
var ErrBulkheadTimeout = errors.New("bulkhead: timeout waiting for slot")

// Bulkhead limits concurrent access to a downstream resource.
type Bulkhead struct {
	name       string
	semaphore  chan struct{}
	maxWait    time.Duration
	mu         sync.Mutex
	active     int
	rejected   int64
	completed  int64
}

// BulkheadConfig holds bulkhead configuration.
type BulkheadConfig struct {
	Name           string        // Name for metrics/logging
	MaxConcurrent  int           // Maximum concurrent requests
	MaxWaitTime    time.Duration // Maximum time to wait for a slot
}

// DefaultBulkheadConfig returns sensible defaults for commerce services.
func DefaultBulkheadConfig(name string) BulkheadConfig {
	return BulkheadConfig{
		Name:          name,
		MaxConcurrent: 50,
		MaxWaitTime:   5 * time.Second,
	}
}

// NewBulkhead creates a new bulkhead with the given config.
func NewBulkhead(cfg BulkheadConfig) *Bulkhead {
	return &Bulkhead{
		name:      cfg.Name,
		semaphore: make(chan struct{}, cfg.MaxConcurrent),
		maxWait:   cfg.MaxWaitTime,
	}
}

// Execute runs the given function within the bulkhead constraints.
// Returns ErrBulkheadFull if no slot is available within the wait timeout.
func (b *Bulkhead) Execute(ctx context.Context, fn func() error) error {
	// Try to acquire a slot with timeout
	timer := time.NewTimer(b.maxWait)
	defer timer.Stop()

	select {
	case b.semaphore <- struct{}{}:
		// Acquired slot
	case <-timer.C:
		b.mu.Lock()
		b.rejected++
		b.mu.Unlock()
		return ErrBulkheadTimeout
	case <-ctx.Done():
		return ctx.Err()
	}

	b.mu.Lock()
	b.active++
	b.mu.Unlock()

	defer func() {
		<-b.semaphore
		b.mu.Lock()
		b.active--
		b.completed++
		b.mu.Unlock()
	}()

	return fn()
}

// Stats returns current bulkhead statistics.
type BulkheadStats struct {
	Name      string
	Active    int
	Rejected  int64
	Completed int64
	Available int
	Capacity  int
}

// Stats returns the current bulkhead metrics.
func (b *Bulkhead) Stats() BulkheadStats {
	b.mu.Lock()
	defer b.mu.Unlock()

	return BulkheadStats{
		Name:      b.name,
		Active:    b.active,
		Rejected:  b.rejected,
		Completed: b.completed,
		Available: cap(b.semaphore) - len(b.semaphore),
		Capacity:  cap(b.semaphore),
	}
}

// Reset resets the bulkhead counters (not the semaphore).
func (b *Bulkhead) Reset() {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.rejected = 0
	b.completed = 0
}
