// Command ask sends one question to an AI model through EasyRoute and prints the answer.
package main

import (
	"context"
	"errors"
	"fmt"
	"os"
	"os/signal"
	"strings"

	"github.com/easyroute-ai/easyroute-examples/examples/go/easyroute"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	defer stop()

	if err := run(ctx, strings.Join(os.Args[1:], " "), os.Getenv("EASYROUTE_API_KEY")); err != nil {
		fmt.Fprintln(os.Stderr, "ask:", err)
		os.Exit(1)
	}
}

func run(ctx context.Context, question, apiKey string) error {
	if question == "" {
		return errors.New(`usage: go run . "your question"`)
	}
	if apiKey == "" {
		return errors.New("set EASYROUTE_API_KEY")
	}

	answer, err := easyroute.New(apiKey).Ask(ctx, question)
	if err != nil {
		return err
	}

	fmt.Println(answer.Text)
	fmt.Fprintf(os.Stderr, "%s: %d input + %d output tokens, %s\n",
		answer.Model, answer.InputTokens, answer.OutputTokens, easyroute.FormatCost(answer.CostUSD))

	return nil
}
