# frozen_string_literal: true

require "minitest/autorun"
require "webmock/minitest"

require_relative "../lib/easyroute"

class TestClient < Minitest::Test
  URL = "https://api.easyroute.space/v1/chat/completions"

  def test_sends_the_documented_request
    stub_answer

    ask("What is a gateway?")

    assert_requested(
      :post, URL,
      times: 1,
      headers: { "Authorization" => "Bearer test-key", "X-EasyRoute-Timeout" => "25000" },
      body: {
        model: "deepseek-v4.1-flash",
        max_completion_tokens: 512,
        messages: [{ role: "user", content: "What is a gateway?" }]
      }
    )
  end

  def test_returns_the_answer_with_tokens_and_cost
    stub_answer(cost: 0.000111)

    expected = EasyRoute::Answer.new(
      text: "It routes API calls.", model: "deepseek-v4.1-flash", input_tokens: 12, output_tokens: 5, cost_usd: 0.000111
    )

    assert_equal expected, ask
  end

  def test_missing_cost_is_unknown_rather_than_zero
    stub_answer

    assert_nil ask.cost_usd
  end

  def test_rejects_an_answer_that_is_cut_off
    stub_answer(finish_reason: "length")

    assert_equal "The answer is incomplete, finish reason: length.", ask_and_fail.message
  end

  def test_rejects_an_empty_answer
    stub_answer(text: " ")

    assert_equal "The model returned an empty answer.", ask_and_fail.message
  end

  {
    "invalid_api_key" => [401, false],
    "insufficient_balance" => [402, false],
    "rate_limited" => [429, true],
    "key_limit_reached" => [429, false],
    "server_is_overloaded" => [503, true],
    "deadline_exceeded" => [504, false]
  }.each do |code, (status, retryable)|
    define_method("test_never_repeats_a_request_failed_with_#{code}") do
      stub_error(status, { message: "Explanation", type: code, code: code })

      error = ask_and_fail(EasyRoute::ApiError)

      assert_equal "EasyRoute error #{status} #{code}: Explanation (request req_test)", error.message
      assert_equal [status, code, "req_test"], [error.status, error.code, error.request_id]
      assert_equal retryable, error.retryable?
      assert_requested :post, URL, times: 1
    end
  end

  def test_reports_the_cost_of_an_interrupted_attempt
    stub_error(504, { message: "Too slow", code: "deadline_exceeded", usage: { cost: 0.0004 } })

    error = ask_and_fail(EasyRoute::ApiError)

    assert_in_delta 0.0004, error.cost_usd
    assert error.message.end_with?("charged $0.000400")
  end

  def test_survives_an_error_that_is_not_json
    stub_request(:post, URL)
      .to_return(status: 502, body: "<h1>Bad Gateway</h1>", headers: { "X-Request-Id" => "req_test" })

    assert_equal "EasyRoute error 502 unknown_error: no explanation (request req_test)", ask_and_fail.message
  end

  def test_does_not_repeat_the_request_after_a_client_timeout
    stub_request(:post, URL).to_timeout

    assert ask_and_fail.message.start_with?("No response from EasyRoute")
    assert_requested :post, URL, times: 1
  end

  private

  def ask(question = "Hi") = EasyRoute::Client.new(api_key: "test-key").ask(question)

  def ask_and_fail(type = EasyRoute::Error) = assert_raises(type) { ask }

  def stub_answer(text: "It routes API calls.", finish_reason: "stop", cost: nil)
    stub_json(
      200,
      id: "chatcmpl-1",
      object: "chat.completion",
      created: 1_798_600_000,
      model: "deepseek-v4.1-flash",
      choices: [{ index: 0, finish_reason: finish_reason, message: { role: "assistant", content: text } }],
      usage: { prompt_tokens: 12, completion_tokens: 5, total_tokens: 17, cost: cost }.compact
    )
  end

  def stub_error(status, error) = stub_json(status, error: error)

  def stub_json(status, body)
    stub_request(:post, URL).to_return(
      status: status,
      body: JSON.generate(body),
      headers: { "Content-Type" => "application/json", "X-Request-Id" => "req_test" }
    )
  end
end
