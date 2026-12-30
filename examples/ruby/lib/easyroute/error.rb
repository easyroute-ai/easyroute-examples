# frozen_string_literal: true

module EasyRoute
  # The question was not answered: EasyRoute did not respond, or the answer is unusable.
  class Error < StandardError; end

  # An error response of EasyRoute.
  class ApiError < Error
    # "deadline_exceeded" is not here on purpose: every interrupted attempt is paid.
    RETRYABLE = %w[rate_limited too_many_concurrent server_is_overloaded].freeze

    # +code+ is stable: "insufficient_balance", "deadline_exceeded" and so on.
    # +request_id+ finds the request in the EasyRoute log.
    # +cost_usd+ is charged for interrupted attempts, nil if unknown or nothing.
    attr_reader :status, :code, :request_id, :cost_usd

    # @param error [OpenAI::Errors::APIStatusError]
    def self.from(error)
      details = error.body.is_a?(Hash) ? error.body.fetch(:error, {}) : {}

      new(
        details.fetch(:message, "no explanation"),
        status: error.status,
        code: details.fetch(:code, "unknown_error"),
        request_id: error.headers&.fetch("x-request-id", nil),
        cost_usd: details.dig(:usage, :cost)
      )
    end

    def initialize(explanation, status:, code:, request_id:, cost_usd:)
      @status = status
      @code = code
      @request_id = request_id
      @cost_usd = cost_usd

      message = "EasyRoute error #{status} #{code}: #{explanation} (request #{request_id})"
      message += format(", charged $%.6f", cost_usd) if cost_usd
      super(message)
    end

    # Whether it makes sense to repeat the request after a pause.
    def retryable? = RETRYABLE.include?(code)
  end
end
