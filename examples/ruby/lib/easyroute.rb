# frozen_string_literal: true

require "openai"

require_relative "easyroute/client"
require_relative "easyroute/error"

# Asks AI models questions through the EasyRoute API with the official OpenAI Ruby SDK.
module EasyRoute
  # A complete reply of the model.
  # +cost_usd+ is nil if the API did not report it, which does not mean "free".
  Answer = Data.define(:text, :model, :input_tokens, :output_tokens, :cost_usd)
end
