package easyroute

import (
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/openai/openai-go/v4/option"
)

const answerBody = `{
	"id": "chatcmpl-1", "object": "chat.completion", "created": 1798600000, "model": "deepseek-v4.1-flash",
	"choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "It routes API calls."}}],
	"usage": {"prompt_tokens": 12, "completion_tokens": 5, "total_tokens": 17, "cost": 0.000111}
}`

// fakeAPI starts a local EasyRoute and returns a client for it with a counter of received requests.
func fakeAPI(t *testing.T, handler http.HandlerFunc) (*Client, *atomic.Int32) {
	t.Helper()

	var requests atomic.Int32
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests.Add(1)
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Request-Id", "req_test")
		handler(w, r)
	}))
	t.Cleanup(server.Close)

	client := New("test-key",
		option.WithBaseURL(server.URL+"/v1"),
		option.WithHTTPClient(server.Client()),
		option.WithRequestTimeout(200*time.Millisecond),
	)

	return client, &requests
}

func respond(status int, body string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(status)
		_, _ = io.WriteString(w, body)
	}
}

func TestAskSendsDocumentedRequest(t *testing.T) {
	client, requests := fakeAPI(t, func(w http.ResponseWriter, r *http.Request) {
		if got := r.Method + " " + r.URL.Path; got != "POST /v1/chat/completions" {
			t.Errorf("request = %s", got)
		}
		if got := r.Header.Get("Authorization"); got != "Bearer test-key" {
			t.Errorf("Authorization = %q", got)
		}
		if got := r.Header.Get("X-EasyRoute-Timeout"); got != "25000" {
			t.Errorf("X-EasyRoute-Timeout = %q", got)
		}

		var body struct {
			Model     string
			MaxTokens int `json:"max_tokens"`
			Messages  []struct{ Role, Content string }
		}
		if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
			t.Errorf("request body: %v", err)
		}
		if body.Model != "deepseek-v4.1-flash" || body.MaxTokens != 512 {
			t.Errorf("model = %q, max_tokens = %d", body.Model, body.MaxTokens)
		}
		if len(body.Messages) != 1 || body.Messages[0].Role != "user" || body.Messages[0].Content != "What is a gateway?" {
			t.Errorf("messages = %+v", body.Messages)
		}

		respond(http.StatusOK, answerBody)(w, r)
	})

	answer, err := client.Ask(t.Context(), "What is a gateway?")
	if err != nil {
		t.Fatal(err)
	}

	if answer.Text != "It routes API calls." || answer.Model != "deepseek-v4.1-flash" {
		t.Errorf("answer = %+v", answer)
	}
	if answer.InputTokens != 12 || answer.OutputTokens != 5 {
		t.Errorf("tokens = %d + %d", answer.InputTokens, answer.OutputTokens)
	}
	if got := FormatCost(answer.CostUSD); got != "$0.000111" {
		t.Errorf("cost = %s", got)
	}
	if got := requests.Load(); got != 1 {
		t.Errorf("requests = %d, want 1", got)
	}
}

func TestAskReportsUnknownCost(t *testing.T) {
	client, _ := fakeAPI(t, respond(http.StatusOK, strings.Replace(answerBody, `, "cost": 0.000111`, "", 1)))

	answer, err := client.Ask(t.Context(), "Hi")
	if err != nil {
		t.Fatal(err)
	}
	if got := FormatCost(answer.CostUSD); got != "cost not reported" {
		t.Errorf("cost = %s", got)
	}
}

func TestAskRejectsUnusableAnswers(t *testing.T) {
	tests := map[string]struct{ old, new, want string }{
		"cut off": {`"stop"`, `"length"`, "incomplete"},
		"empty":   {"It routes API calls.", " ", "empty answer"},
	}
	for name, test := range tests {
		t.Run(name, func(t *testing.T) {
			client, _ := fakeAPI(t, respond(http.StatusOK, strings.Replace(answerBody, test.old, test.new, 1)))

			if _, err := client.Ask(t.Context(), "Hi"); err == nil || !strings.Contains(err.Error(), test.want) {
				t.Errorf("error = %v, want %q", err, test.want)
			}
		})
	}
}

func TestAskNeverRepeatsFailedRequest(t *testing.T) {
	tests := []struct {
		status    int
		code      string
		retryable bool
	}{
		{http.StatusUnauthorized, "invalid_api_key", false},
		{http.StatusPaymentRequired, "insufficient_balance", false},
		{http.StatusTooManyRequests, "rate_limited", true},
		{http.StatusTooManyRequests, "key_limit_reached", false},
		{http.StatusServiceUnavailable, "server_is_overloaded", true},
		{http.StatusGatewayTimeout, "deadline_exceeded", false},
	}
	for _, test := range tests {
		t.Run(test.code, func(t *testing.T) {
			client, requests := fakeAPI(t, respond(test.status,
				`{"error": {"message": "Explanation", "type": "`+test.code+`", "code": "`+test.code+`"}}`))

			_, err := client.Ask(t.Context(), "Hi")

			var failure *Error
			if !errors.As(err, &failure) {
				t.Fatalf("error = %v, want *Error", err)
			}
			if failure.Status != test.status || failure.Code != test.code || failure.Message != "Explanation" {
				t.Errorf("error = %+v", failure)
			}
			if failure.RequestID != "req_test" {
				t.Errorf("RequestID = %q", failure.RequestID)
			}
			if failure.Retryable() != test.retryable {
				t.Errorf("Retryable() = %t", failure.Retryable())
			}
			if got := requests.Load(); got != 1 {
				t.Errorf("requests = %d, want 1", got)
			}
		})
	}
}

func TestAskSurvivesErrorThatIsNotJSON(t *testing.T) {
	client, _ := fakeAPI(t, respond(http.StatusBadGateway, "<h1>Bad Gateway</h1>"))

	_, err := client.Ask(t.Context(), "Hi")
	if want := "EasyRoute error 502 unknown_error: Bad Gateway (request req_test)"; err == nil || err.Error() != want {
		t.Errorf("error = %v, want %s", err, want)
	}
}

func TestAskReportsCostOfInterruptedAttempt(t *testing.T) {
	client, _ := fakeAPI(t, respond(http.StatusGatewayTimeout, `{"error": {
		"message": "Too slow", "type": "deadline_exceeded", "code": "deadline_exceeded",
		"usage": {"cost": 0.0004, "cost_details": {"answer": 0, "interrupted": 0.0004, "interrupted_pending": 0}}
	}}`))

	_, err := client.Ask(t.Context(), "Hi")
	if err == nil || !strings.HasSuffix(err.Error(), "charged $0.000400") {
		t.Errorf("error = %v", err)
	}
}

func TestAskDoesNotRepeatAfterClientTimeout(t *testing.T) {
	client, requests := fakeAPI(t, func(_ http.ResponseWriter, r *http.Request) {
		_, _ = io.Copy(io.Discard, r.Body)
		<-r.Context().Done()
	})

	_, err := client.Ask(t.Context(), "Hi")
	if err == nil || !strings.Contains(err.Error(), "no response from EasyRoute") {
		t.Errorf("error = %v", err)
	}
	if got := requests.Load(); got != 1 {
		t.Errorf("requests = %d, want 1", got)
	}
}
