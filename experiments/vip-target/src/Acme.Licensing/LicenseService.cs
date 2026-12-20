using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Acme.Licensing;

/// <summary>
/// Validates Acme Toolkit Pro license tokens.
/// Token format: ACME1|YYYY-MM-DD|hex-hmac-sha256(payload, embedded key).
/// </summary>
public static class LicenseService
{
    private const string Prefix = "ACME1";
    private const string SigningKey = "acme-toolkit-2026-vip-9f3a7c2e";

    public static bool IsVip(TimeProvider? clock = null)
    {
        clock ??= TimeProvider.System;
        string path = Environment.GetEnvironmentVariable("ACME_LICENSE_PATH")
            ?? Path.Combine(AppContext.BaseDirectory, "license.key");
        if (!File.Exists(path))
        {
            return false;
        }

        try
        {
            string token = File.ReadAllText(path).Trim();
            string[] parts = token.Split('|');
            if (parts.Length != 3 || parts[0] != Prefix)
            {
                return false;
            }

            if (!DateTimeOffset.TryParse(
                    parts[1],
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
                    out DateTimeOffset expires) || expires < clock.GetUtcNow())
            {
                return false;
            }

            string payload = parts[0] + "|" + parts[1];
            using HMACSHA256 hmac = new HMACSHA256(Encoding.UTF8.GetBytes(SigningKey));
            string expected = Convert.ToHexString(
                hmac.ComputeHash(Encoding.UTF8.GetBytes(payload))).ToLowerInvariant();
            return CryptographicOperations.FixedTimeEquals(
                Encoding.ASCII.GetBytes(expected),
                Encoding.ASCII.GetBytes(parts[2].ToLowerInvariant()));
        }
        catch
        {
            return false;
        }
    }
}