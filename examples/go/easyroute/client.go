// Package easyroute asks AI models questions through the EasyRoute API
// with the official OpenAI Go SDK.
package easyroute

import (
	"context"
	"errors"
	"fmt"
	"strconv"
	"strings"
	"time"

	"github.com/openai/openai-go/v4"
	"github.com/openai/openai-go/v4/option"
)

const (
	baseURL   = "https://api.easyroute.space/v1"
	model     = "deepseek-v4.1-flash"
	maxTokens = 512

	// EasyRoute stops waiting for the model after serverTimeout. The client waits a little longer:
	// a request abandoned by the client is still completed by the model and charged in full.
	serverTimeout = 25 * time.Second
	clientTimeout = 30 * time.Second
)

// Client sends questions to EasyRoute.
type Client struct {
	api openai.Client
}

// Answer is a complete reply of the model.
type Answer struct {
	Text         string
	Model        string
	InputTokens  int64
	OutputTokens int64
	CostUSD      *float64 // nil if the API did not report it, which does not mean "free"
}

// New returns a client that never retries on its own: one call to Ask is at most one paid request.
// Options override the defaults, for example option.WithRequestTimeout.
func New(apiKey string, opts ...option.RequestOption) *Client {
	defaults := []option.RequestOption{
		option.WithAPIKey(apiKey),
		option.WithBaseURL(baseURL),
		option.WithMaxRetries(0),
		option.WithRequestTimeout(clientTimeout),
		option.WithHeader("X-EasyRoute-Timeout", strconv.FormatInt(serverTimeout.Milliseconds(), 10)),
	}

	return &Client{api: openai.NewClient(append(defaults, opts...)...)}
}

// Ask sends one question and returns the answer with its token usage and cost.
// If EasyRoute responds with an error, Ask returns an [*Error].
func (c *Client) Ask(ctx context.Context, question string) (*Answer, error) {
	completion, err := c.api.Chat.Completions.New(ctx, openai.ChatCompletionNewParams{
		Model:     model,
		Messages:  []openai.ChatCompletionMessageParamUnion{openai.UserMessage(question)},
		MaxTokens: openai.Int(maxTokens),
	})
	if err != nil {
		return nil, wrapError(err)
	}

	text, err := completeText(completion)
	if err != nil {
		return nil, err
	}

	return &Answer{
		Text:         text,
		Model:        completion.Model,
		InputTokens:  completion.Usage.PromptTokens,
		OutputTokens: completion.Usage.CompletionTokens,
		CostUSD:      parseCost(completion.Usage.RawJSON()),
	}, nil
}

// completeText returns the text of the answer, or an error if it is empty or cut off.
func completeText(completion *openai.ChatCompletion) (string, error) {
	if len(completion.Choices) == 0 {
		return "", errors.New("the model returned no answer")
	}

	choice := completion.Choices[0]
	if choice.FinishReason != "stop" {
		return "", fmt.Errorf("the answer is incomplete, finish reason: %s", choice.FinishReason)
	}

	text := strings.TrimSpace(choice.Message.Content)
	if text == "" {
		return "", errors.New("the model returned an empty answer")
	}

	return text, nil
}
