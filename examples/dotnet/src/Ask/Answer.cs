namespace EasyRoute;

/// <summary>A complete reply of the model.</summary>
/// <param name="CostUsd">Null if the API did not report it, which does not mean "free".</param>
public sealed record Answer(string Text, string Model, int InputTokens, int OutputTokens, decimal? CostUsd);
