# frozen_string_literal: true

module EasyRoute
  # Sends questions to EasyRoute. Never retries on its own: one call to #ask is at most one paid request.
  class Client
    BASE_URL = "https://api.easyroute.space/v1"
    MODEL = "deepseek-v4.1-flash"
    MAX_TOKENS = 512

    # EasyRoute stops waiting for the model after SERVER_TIMEOUT. The client waits a little longer:
    # a request abandoned by the client is still completed by the model and charged in full.
    SERVER_TIMEOUT = 25
    CLIENT_TIMEOUT = 30

    def initialize(api_key:)
      @openai = OpenAI::Client.new(
        api_key: api_key,
        base_url: BASE_URL,
        max_retries: 0,
        timeout: CLIENT_TIMEOUT
      )
    end

    # @return [Answer]
    # @raise [Error] if the question was not answered
    def ask(question)
      completion = @openai.chat.completions.create(
        model: MODEL,
        max_completion_tokens: MAX_TOKENS,
        messages: [{ role: :user, content: question }],
        request_options: { extra_headers: { "x-easyroute-timeout" => (SERVER_TIMEOUT * 1000).to_s } }
      )

      build_answer(completion)
    rescue OpenAI::Errors::APIStatusError => e
      raise ApiError.from(e)
    rescue OpenAI::Errors::APIConnectionError => e
      raise Error, "No response from EasyRoute: #{e.message}"
    end

    private

    def build_answer(completion)
      usage = completion.usage

      Answer.new(
        text: complete_text(completion.choices.first),
        model: completion.model,
        input_tokens: usage&.prompt_tokens.to_i,
        output_tokens: usage&.completion_tokens.to_i,
        cost_usd: usage&.[](:cost)
      )
    end

    # Returns the text of the answer unless it is empty or cut off.
    def complete_text(choice)
      raise Error, "The model returned no answer." unless choice
      raise Error, "The answer is incomplete, finish reason: #{choice.finish_reason}." if choice.finish_reason != :stop

      text = choice.message.content.to_s.strip
      raise Error, "The model returned an empty answer." if text.empty?

      text
    end
  end
end
