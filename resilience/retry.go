// Retry with exponential backoff and jitter for commerce services.
// Prevents thundering herd during partial outages by spreading retry
// attempts across a randomised time window.
package resilience

import (
	"context"
	"math"
	"math/rand"
	"time"
)

// RetryConfig holds retry configuration.
type RetryConfig struct {
	MaxAttempts    int           // Maximum number of retry attempts
	InitialDelay   time.Duration // Initial delay before first retry
	MaxDelay       time.Duration // Maximum delay between retries
	Multiplier     float64       // Backoff multiplier
	JitterFraction float64       // Fraction of delay to add as jitter (0.0-1.0)
}

// DefaultRetryConfig returns sensible defaults for commerce services.
func DefaultRetryConfig() RetryConfig {
	return RetryConfig{
		MaxAttempts:    3,
		InitialDelay:   100 * time.Millisecond,
		MaxDelay:       5 * time.Second,
		Multiplier:     2.0,
		JitterFraction: 0.25,
	}
}

// RetryResult holds the result of a retry operation.
type RetryResult struct {
	Attempts int
	LastErr  error
	Duration time.Duration
}

// RetryWithBackoff executes the given function with exponential backoff and jitter.
// Respects context cancellation for graceful shutdown during incidents.
func RetryWithBackoff(ctx context.Context, cfg RetryConfig, fn func() error) RetryResult {
	start := time.Now()
	var lastErr error

	for attempt := 0; attempt < cfg.MaxAttempts; attempt++ {
		if err := ctx.Err(); err != nil {
			return RetryResult{
				Attempts: attempt,
				LastErr:  err,
				Duration: time.Since(start),
			}
		}

		lastErr = fn()
		if lastErr == nil {
			return RetryResult{
				Attempts: attempt + 1,
				LastErr:  nil,
				Duration: time.Since(start),
			}
		}

		if attempt < cfg.MaxAttempts-1 {
			delay := calculateDelay(cfg, attempt)
			select {
			case <-ctx.Done():
				return RetryResult{
					Attempts: attempt + 1,
					LastErr:  ctx.Err(),
					Duration: time.Since(start),
				}
			case <-time.After(delay):
			}
		}
	}

	return RetryResult{
		Attempts: cfg.MaxAttempts,
		LastErr:  lastErr,
		Duration: time.Since(start),
	}
}

// calculateDelay computes the backoff delay with jitter for a given attempt.
func calculateDelay(cfg RetryConfig, attempt int) time.Duration {
	delay := float64(cfg.InitialDelay) * math.Pow(cfg.Multiplier, float64(attempt))

	if delay > float64(cfg.MaxDelay) {
		delay = float64(cfg.MaxDelay)
	}

	// Add jitter to prevent thundering herd
	jitter := delay * cfg.JitterFraction * (rand.Float64()*2 - 1)
	delay += jitter

	if delay < 0 {
		delay = 0
	}

	return time.Duration(delay)
}

// IsRetryable determines if an error should be retried.
// Commerce-specific: payment timeouts and gateway errors are retryable,
// but validation errors and auth failures are not.
func IsRetryable(err error) bool {
	if err == nil {
		return false
	}
	// In production, check for specific error types:
	// - TimeoutError: retryable
	// - GatewayError (502, 503, 504): retryable
	// - ValidationError: not retryable
	// - AuthError: not retryable
	// - RateLimitError: retryable with longer backoff
	return true
}
