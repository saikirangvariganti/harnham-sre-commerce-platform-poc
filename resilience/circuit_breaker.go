// Package resilience implements reliability patterns for commerce services.
// Circuit breaker prevents cascading failures by stopping requests to
// unhealthy downstream services after a configurable failure threshold.
package resilience

import (
	"errors"
	"sync"
	"time"
)

// State represents the circuit breaker state.
type State int

const (
	StateClosed   State = iota // Normal operation — requests pass through
	StateOpen                  // Failures exceeded threshold — requests blocked
	StateHalfOpen              // Testing recovery — limited requests allowed
)

// ErrCircuitOpen is returned when the circuit breaker is open.
var ErrCircuitOpen = errors.New("circuit breaker is open")

// ErrCircuitHalfOpenLimitReached is returned when half-open probe limit is hit.
var ErrCircuitHalfOpenLimitReached = errors.New("circuit breaker half-open limit reached")

// CircuitBreaker implements the circuit breaker pattern for commerce services.
type CircuitBreaker struct {
	mu               sync.Mutex
	state            State
	failureCount     int
	successCount     int
	failureThreshold int
	successThreshold int
	timeout          time.Duration
	lastFailureTime  time.Time
	halfOpenMax      int
	halfOpenCount    int
	onStateChange    func(from, to State)
}

// Config holds circuit breaker configuration.
type Config struct {
	FailureThreshold int           // Number of failures before opening
	SuccessThreshold int           // Number of successes in half-open before closing
	Timeout          time.Duration // Time before transitioning from open to half-open
	HalfOpenMax      int           // Max concurrent requests in half-open state
	OnStateChange    func(from, to State)
}

// DefaultConfig returns sensible defaults for commerce services.
func DefaultConfig() Config {
	return Config{
		FailureThreshold: 5,
		SuccessThreshold: 3,
		Timeout:          30 * time.Second,
		HalfOpenMax:      1,
	}
}

// NewCircuitBreaker creates a new circuit breaker with the given config.
func NewCircuitBreaker(cfg Config) *CircuitBreaker {
	return &CircuitBreaker{
		state:            StateClosed,
		failureThreshold: cfg.FailureThreshold,
		successThreshold: cfg.SuccessThreshold,
		timeout:          cfg.Timeout,
		halfOpenMax:      cfg.HalfOpenMax,
		onStateChange:    cfg.OnStateChange,
	}
}

// Execute runs the given function through the circuit breaker.
// Returns ErrCircuitOpen if the circuit is open and timeout has not elapsed.
func (cb *CircuitBreaker) Execute(fn func() error) error {
	cb.mu.Lock()

	switch cb.state {
	case StateOpen:
		if time.Since(cb.lastFailureTime) > cb.timeout {
			cb.transitionTo(StateHalfOpen)
			cb.halfOpenCount = 1
			cb.mu.Unlock()
			return cb.executeAndRecord(fn)
		}
		cb.mu.Unlock()
		return ErrCircuitOpen

	case StateHalfOpen:
		if cb.halfOpenCount >= cb.halfOpenMax {
			cb.mu.Unlock()
			return ErrCircuitHalfOpenLimitReached
		}
		cb.halfOpenCount++
		cb.mu.Unlock()
		return cb.executeAndRecord(fn)

	default: // StateClosed
		cb.mu.Unlock()
		return cb.executeAndRecord(fn)
	}
}

func (cb *CircuitBreaker) executeAndRecord(fn func() error) error {
	err := fn()

	cb.mu.Lock()
	defer cb.mu.Unlock()

	if err != nil {
		cb.failureCount++
		cb.lastFailureTime = time.Now()

		if cb.state == StateHalfOpen {
			cb.transitionTo(StateOpen)
		} else if cb.failureCount >= cb.failureThreshold {
			cb.transitionTo(StateOpen)
		}
		return err
	}

	if cb.state == StateHalfOpen {
		cb.successCount++
		if cb.successCount >= cb.successThreshold {
			cb.transitionTo(StateClosed)
		}
	} else {
		cb.failureCount = 0
	}

	return nil
}

func (cb *CircuitBreaker) transitionTo(newState State) {
	oldState := cb.state
	cb.state = newState
	cb.failureCount = 0
	cb.successCount = 0
	cb.halfOpenCount = 0

	if cb.onStateChange != nil {
		cb.onStateChange(oldState, newState)
	}
}

// State returns the current state of the circuit breaker.
func (cb *CircuitBreaker) State() State {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	return cb.state
}

// Reset resets the circuit breaker to closed state.
func (cb *CircuitBreaker) Reset() {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	cb.transitionTo(StateClosed)
}
