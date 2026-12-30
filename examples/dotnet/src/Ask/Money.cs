using System.Globalization;

namespace EasyRoute;

internal static class Money
{
    public static string Format(decimal usd) => "$" + usd.ToString("0.000000", CultureInfo.InvariantCulture);

    public static decimal? Parse(string? usd) =>
        decimal.TryParse(usd, NumberStyles.Float, CultureInfo.InvariantCulture, out var value) ? value : null;
}
