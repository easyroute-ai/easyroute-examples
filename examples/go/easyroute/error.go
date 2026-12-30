package easyroute

import (
	"cmp"
	"errors"
	"fmt"
	"net/http"

	"github.com/openai/openai-go/v4"
)

// Error is an error response of EasyRoute.
type Error struct {
	Status    int
	Code      string   // stable: "insufficient_balance", "deadline_exceeded" and so on
	Message   string   // for people, in the language of the account
	RequestID string   // finds the request in the EasyRoute log
	CostUSD   *float64 // charged for interrupted attempts, nil if unknown or nothing

	cause error
}

func (e *Error) Error() string {
	text := fmt.Sprintf("EasyRoute error %d %s: %s (request %s)", e.Status, e.Code, e.Message, e.RequestID)
	if e.CostUSD != nil {
		text += ", charged " + FormatCost(e.CostUSD)
	}

	return text
}

func (e *Error) Unwrap() error { return e.cause }

// Retryable reports whether it makes sense to repeat the request after a pause.
// "deadline_exceeded" is not on the list on purpose: every interrupted attempt is paid.
func (e *Error) Retryable() bool {
	switch e.Code {
	case "rate_limited", "too_many_concurrent", "server_is_overloaded":
		return true
	default:
		return false
	}
}

func wrapError(err error) error {
	var api *openai.Error
	if !errors.As(err, &api) {
		return fmt.Errorf("no response from EasyRoute: %w", err)
	}

	return &Error{
		Status:    api.StatusCode,
		Code:      cmp.Or(api.Code, "unknown_error"),
		Message:   cmp.Or(api.Message, http.StatusText(api.StatusCode)),
		RequestID: api.Response.Header.Get("X-Request-Id"),
		CostUSD:   parseCost(api.JSON.ExtraFields["usage"].Raw()),
		cause:     err,
	}
}
